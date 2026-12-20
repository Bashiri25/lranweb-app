from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import (
    Order,
    OrderItem,
    PaymentTransaction,
    Product,
    StoreDiscountCode,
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

    items = list(OrderItem.objects.filter(order=order).order_by("product_id", "pk"))
    quantities_by_product = {}
    for item in items:
        quantities_by_product[item.product_id] = (
            quantities_by_product.get(item.product_id, 0) + item.quantity
        )

    locked_products = {
        product.pk: product
        for product in Product.objects.select_for_update()
        .filter(pk__in=sorted(quantities_by_product))
        .order_by("pk")
    }
    for product_id, quantity in quantities_by_product.items():
        product = locked_products.get(product_id)
        if product is not None:
            product.stock_quantity += quantity
            product.save(update_fields=["stock_quantity", "updated_at"])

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
def expire_overdue_orders(*, batch_size=100, now=None):
    """Expire a bounded batch; safe to run repeatedly from multiple workers."""
    now = now or timezone.now()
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
