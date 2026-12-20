from django.db import transaction, models
from django.db.models import F
from django.utils import timezone

from .models import (
    Order,
    OrderItem,
    PaymentTransaction,
    PaymentCapture,
    SellerPaymentAllocation,
    Product,
    ProductVariant,
    InventoryMovement,
    StoreDiscountCode,
    PlatformCommissionRule,
)


@transaction.atomic
def release_unpaid_order(order_id, *, now=None, allow_before_deadline=False):
    """
    Atomically release stock and discount reservations for an unpaid order.
    Returns True only when this call performs the cancellation.
    """
    now = now or timezone.now()
    try:
        order = Order.objects.select_for_update().get(pk=order_id)
    except Order.DoesNotExist:
        return False

    if order.status != Order.Status.PENDING:
        return False

    if not allow_before_deadline and order.payment_expires_at > now:
        return False

    payments = PaymentTransaction.objects.select_for_update().filter(order=order)
    if payments.filter(status__in=[
        PaymentTransaction.Status.PENDING,
        PaymentTransaction.Status.SUCCEEDED,
    ]).exists():
        # A provider-side payment may still be settling. Never release stock
        # while its outcome is uncertain; reconcile it with the gateway first.
        return False

    items = list(
        OrderItem.objects.filter(order=order)
        .order_by("variant_id", "product_id", "pk")
    )
    product_ids = sorted({item.product_id for item in items if item.variant_id is None})
    variant_ids = sorted({item.variant_id for item in items if item.variant_id is not None})
    locked_products = {
        product.pk: product
        for product in Product.objects.select_for_update()
        .filter(pk__in=product_ids).order_by("pk")
    }
    locked_variants = {
        variant.pk: variant
        for variant in ProductVariant.objects.select_for_update()
        .filter(pk__in=variant_ids).order_by("pk")
    }

    for item in items:
        target = (
            locked_variants.get(item.variant_id)
            if item.variant_id is not None
            else locked_products.get(item.product_id)
        )
        if target is None:
            # Do not silently mark an order released if its reserved stock target vanished.
            raise ValueError("Reserved inventory target is missing; manual reconciliation is required.")
        before = target.stock_quantity
        after = before + item.quantity
        target.stock_quantity = after
        target.save(update_fields=["stock_quantity", "updated_at"])
        InventoryMovement.objects.create(
            seller=item.seller,
            product=item.product,
            variant_id=item.variant_id,
            order_item=item,
            actor=order.buyer,
            quantity_delta=item.quantity,
            quantity_before=before,
            quantity_after=after,
            reason=InventoryMovement.Reason.ORDER_RELEASED,
            note=f"آزادسازی سفارش {order.public_id}",
            idempotency_key=f"order:{order.public_id}:item:{item.pk}:release",
        )

    redemptions = list(
        order.discount_redemptions.select_for_update()
        .filter(is_released=False)
        .order_by("discount_code_id", "pk")
    )
    discount_ids = sorted({row.discount_code_id for row in redemptions})
    # Lock discount counters in a deterministic order to reduce deadlocks.
    list(
        StoreDiscountCode.objects.select_for_update()
        .filter(pk__in=discount_ids)
        .order_by("pk")
    )
    for redemption in redemptions:
        StoreDiscountCode.objects.filter(
            pk=redemption.discount_code_id,
            usage_count__gt=0,
        ).update(usage_count=F("usage_count") - 1)
        redemption.is_released = True
        redemption.save(update_fields=["is_released"])

    payments.filter(status=PaymentTransaction.Status.CREATED).update(
        status=PaymentTransaction.Status.EXPIRED
    )
    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status", "updated_at"])
    return True


@transaction.atomic
def fail_unpaid_payment_and_release(payment_id, *, reason):
    """Fail a provider-confirmed unsuccessful attempt and release its order once."""
    payment = PaymentTransaction.objects.select_for_update().select_related("order").filter(
        pk=payment_id
    ).first()
    if payment is None or payment.status != PaymentTransaction.Status.PENDING:
        return False
    order = Order.objects.select_for_update().get(pk=payment.order_id)
    if order.status != Order.Status.PENDING:
        return False
    if PaymentCapture.objects.filter(transaction=payment).exists():
        return False
    payment.status = PaymentTransaction.Status.FAILED
    payment.failure_reason = str(reason)[:300]
    payment.save(update_fields=["status", "failure_reason", "updated_at"])
    return release_unpaid_order(order.pk, allow_before_deadline=True)


@transaction.atomic
def expire_discount_codes(*, now=None, batch_size=500):
    """Deactivate expired codes while preserving their immutable redemption history."""
    now = now or timezone.now()
    ids = list(
        StoreDiscountCode.objects.filter(
            is_active=True, is_exhausted=False, deleted_at__isnull=True,
            ends_at__lte=now,
        ).order_by("pk").values_list("pk", flat=True)[:batch_size]
    )
    if ids:
        StoreDiscountCode.objects.filter(pk__in=ids).update(is_active=False)
    return len(ids)


@transaction.atomic
def expire_overdue_orders(*, batch_size=100, now=None):
    """Expire a bounded batch; safe to run repeatedly from multiple workers."""
    now = now or timezone.now()
    expire_discount_codes(now=now)
    order_ids = list(
        Order.objects.filter(
            status=Order.Status.PENDING,
            payment_expires_at__lte=now,
        )
        .order_by("payment_expires_at", "pk")
        .values_list("pk", flat=True)[:batch_size]
    )
    expired = 0
    for order_id in order_ids:
        if release_unpaid_order(order_id, now=now):
            expired += 1
    return expired


@transaction.atomic
def record_verified_payment(
    transaction_id, *, provider, provider_reference, captured_amount,
    currency="IRR", verified_at=None,
):
    """
    Persist a payment only after a trusted provider adapter has verified it
    server-to-server. Never call this with untrusted browser callback fields.
    The capture amount is the customer's actual net payment after discounts.
    """
    verified_at = verified_at or timezone.now()
    payment = PaymentTransaction.objects.select_for_update().select_related("order").get(
        pk=transaction_id
    )
    order = Order.objects.select_for_update().get(pk=payment.order_id)

    if not provider or provider == "unconfigured" or provider != payment.provider:
        raise ValueError("Payment provider does not match the initialized transaction.")
    if not provider_reference or len(provider_reference) > 160:
        raise ValueError("A valid provider reference is required.")
    if currency != payment.currency or currency != order.currency:
        raise ValueError("Payment currency mismatch.")
    if captured_amount != payment.amount or captured_amount != order.total_amount:
        raise ValueError("Captured amount does not match the discounted order total.")

    existing = PaymentCapture.objects.filter(transaction=payment).first()
    if existing:
        if (
            existing.provider == provider
            and existing.provider_reference == provider_reference
            and existing.amount == captured_amount
        ):
            return existing
        raise ValueError("This payment transaction already has a different capture.")

    if order.status != Order.Status.PENDING:
        raise ValueError("Order is not awaiting payment.")
    if payment.status != PaymentTransaction.Status.PENDING:
        raise ValueError("Only a pending provider transaction can be captured.")
    if PaymentCapture.objects.filter(order=order).exists():
        raise ValueError("This order already has a verified payment capture.")

    order_items = list(OrderItem.objects.select_for_update().filter(order=order).order_by("pk"))
    if not order_items or any(
        item.commission_rate_bps is None or item.commission_basis is None
        for item in order_items
    ):
        raise ValueError("A valid commission rate and basis must be snapshotted before payment capture.")

    seller_subtotals = {}
    for seller_id, subtotal in (
        OrderItem.objects.filter(order=order)
        .values("seller_id")
        .annotate(total=models.Sum("line_total"))
        .values_list("seller_id", "total")
    ):
        seller_subtotals[seller_id] = subtotal

    seller_discounts = {}
    platform_discounts = {}
    redemptions = order.discount_redemptions.filter(is_released=False).select_related(
        "discount_code"
    )
    for redemption in redemptions:
        code = redemption.discount_code
        recorded = redemption.seller_allocations or {}
        if not recorded:
            # Backward compatibility for redemptions created before per-store allocation.
            if code.issuer == code.Issuer.PLATFORM:
                raise ValueError("Platform-funded legacy redemption has no auditable store allocation.")
            recorded = {str(code.seller_id): redemption.discount_amount}
        target = platform_discounts if code.issuer == code.Issuer.PLATFORM else seller_discounts
        for seller_key, amount in recorded.items():
            seller_id = int(seller_key)
            target[seller_id] = target.get(seller_id, 0) + int(amount)

    allocations = []
    allocated_total = 0
    commission_by_seller = {}
    for seller_id, subtotal in sorted(seller_subtotals.items()):
        seller_discount = seller_discounts.get(seller_id, 0)
        platform_discount = platform_discounts.get(seller_id, 0)
        combined_discount = seller_discount + platform_discount
        if combined_discount > subtotal:
            raise ValueError("Combined discounts exceed that store's order subtotal.")
        seller_payable = subtotal - seller_discount
        customer_paid = seller_payable - platform_discount

        seller_items = [item for item in order_items if item.seller_id == seller_id]
        shares = {}
        allocated_discount = 0
        for item in seller_items:
            share = (combined_discount * item.line_total) // subtotal
            shares[item.pk] = share
            allocated_discount += share
        remainder = combined_discount - allocated_discount
        for item in seller_items[:remainder]:
            shares[item.pk] += 1

        commission_total = 0
        for item in seller_items:
            if item.commission_basis == "seller_gross":
                commission_base = item.line_total
            elif item.commission_basis == "customer_paid":
                commission_base = item.line_total - shares[item.pk]
            else:
                raise ValueError("Unknown commission calculation basis.")
            commission_amount = (commission_base * item.commission_rate_bps) // 10000
            item.commission_amount = commission_amount
            item.commission_status = "calculated"
            commission_total += commission_amount
        OrderItem.objects.bulk_update(
            seller_items, ["commission_amount", "commission_status"]
        )
        seller_receivable = seller_payable - commission_total
        if seller_receivable < 0:
            raise ValueError("Commission exceeds the seller's payable balance.")
        commission_by_seller[seller_id] = commission_total
        allocations.append((
            seller_id, subtotal, seller_discount, platform_discount,
            seller_payable, commission_total, seller_receivable, customer_paid,
        ))
        allocated_total += customer_paid

    if allocated_total != captured_amount:
        raise ValueError("Per-store net allocations do not equal the verified capture amount.")

    capture = PaymentCapture.objects.create(
        transaction=payment,
        order=order,
        provider=provider,
        provider_reference=provider_reference,
        amount=captured_amount,
        currency=currency,
        verified_at=verified_at,
    )
    SellerPaymentAllocation.objects.bulk_create([
        SellerPaymentAllocation(
            capture=capture,
            seller_id=seller_id,
            subtotal_amount=subtotal,
            discount_amount=seller_discount,
            platform_discount_amount=platform_discount,
            seller_payable_amount=seller_payable,
            commission_amount=commission_total,
            seller_receivable_amount=seller_receivable,
            commission_status="calculated",
            net_paid_amount=customer_paid,
        )
        for (
            seller_id, subtotal, seller_discount, platform_discount,
            seller_payable, commission_total, seller_receivable, customer_paid,
        ) in allocations
    ])

    payment.status = PaymentTransaction.Status.SUCCEEDED
    payment.provider_reference = provider_reference
    payment.failure_reason = ""
    payment.save(update_fields=["status", "provider_reference", "failure_reason", "updated_at"])
    order.status = Order.Status.PAID
    order.save(update_fields=["status", "updated_at"])
    return capture


def resolve_commission_rule(*, seller_id, category, at=None):
    """Select the most specific active rule; seller overrides category, category overrides global."""
    at = at or timezone.now()
    common = {
        "is_active": True,
        "effective_from__lte": at,
    }
    active = PlatformCommissionRule.objects.filter(**common).filter(
        models.Q(effective_until__isnull=True) | models.Q(effective_until__gt=at)
    )
    candidates = [
        active.filter(scope=PlatformCommissionRule.Scope.SELLER, seller_id=seller_id).order_by("-version").first(),
        active.filter(scope=PlatformCommissionRule.Scope.CATEGORY, category_key=category).order_by("-version").first(),
        active.filter(scope=PlatformCommissionRule.Scope.GLOBAL).order_by("-version").first(),
    ]
    return next((rule for rule in candidates if rule is not None), None)

