from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.commercial.models import DiscountRedemption
from .models import (
    Order, PaymentTransaction, SellerSettlement, PlatformRevenueEntry,
)


@transaction.atomic
def create_order_financial_entries(order):
    """Create one seller settlement per seller and one platform revenue row."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status not in (Order.Status.PAID, Order.Status.PROCESSING, Order.Status.SHIPPED, Order.Status.COMPLETED):
        raise ValidationError("فقط سفارش پرداخت‌شده می‌تواند وارد دفتر مالی شود.")

    grouped = {}
    for item in order.items.select_related("seller").all():
        row = grouped.setdefault(item.seller_id, {
            "seller": item.seller,
            "gross": 0,
            "discount": 0,
            "commission": 0,
            "net": 0,
        })
        row["gross"] += item.line_total
        row["discount"] += item.discount_amount
        row["commission"] += item.commission_amount
        row["net"] += item.line_total - item.discount_amount - item.commission_amount

    total_gross = sum(row["gross"] for row in grouped.values())
    total_discount = sum(row["discount"] for row in grouped.values())
    total_commission = sum(row["commission"] for row in grouped.values())
    total_net = sum(row["net"] for row in grouped.values())
    if total_gross != order.subtotal_amount or total_discount != order.discount_amount:
        raise ValidationError("جمع اقلام سفارش با جمع مالی سفارش تطابق ندارد.")
    if total_commission != order.commission_amount or total_net + total_commission != order.total_amount:
        raise ValidationError("محاسبات سهم فروشندگان و پورسانت با مبلغ سفارش تطابق ندارد.")
    for row in grouped.values():
        SellerSettlement.objects.get_or_create(
            order=order,
            seller=row["seller"],
            defaults={
                "gross_amount": row["gross"],
                "discount_amount": row["discount"],
                "commission_amount": row["commission"],
                "net_amount": row["net"],
                "currency": order.currency,
                "status": SellerSettlement.Status.ON_HOLD,
            },
        )
    PlatformRevenueEntry.objects.get_or_create(
        order=order,
        defaults={"commission_amount": total_commission, "currency": order.currency},
    )

    # Mirror each finalized marketplace item commission into the shared immutable
    # commercial ledger. Use the original pricing timestamp so later rule changes
    # can never alter an already-created order's commission snapshot.
    from apps.commercial.services import record_commission_charge
    assessed_at = order.commission_pricing_at or order.created_at
    for item in order.items.select_related("product").all():
        record_commission_charge(
            scope="marketplace",
            category=(item.product.category or "default").strip().lower() or "default",
            target_type="marketplace_order_item",
            target_reference=str(item.pk),
            base_amount=item.line_total - item.discount_amount,
            currency=order.currency,
            assessed_at=assessed_at,
            rule_snapshot=item.commission_rule,
            rate_snapshot=item.commission_rate,
            amount_snapshot=item.commission_amount,
        )
    return len(grouped)


@transaction.atomic
def confirm_payment_success(payment, provider_reference, *, verified=False):
    """Call only after a payment-provider adapter has cryptographically verified the callback."""
    if verified is not True:
        raise ValidationError("تأیید پرداخت بدون اعتبارسنجی معتبر درگاه مجاز نیست.")
    reference = str(provider_reference or "").strip()
    if not reference or len(reference) > 160:
        raise ValidationError({"provider_reference": "شناسه پیگیری معتبر درگاه الزامی است."})

    payment = PaymentTransaction.objects.select_for_update().select_related("order").get(pk=payment.pk)
    order = Order.objects.select_for_update().get(pk=payment.order_id)
    if payment.status == PaymentTransaction.Status.SUCCEEDED:
        if payment.provider_reference != reference:
            raise ValidationError("این پرداخت قبلاً با شناسه پیگیری دیگری تأیید شده است.")
        return payment
    if payment.status not in (PaymentTransaction.Status.CREATED, PaymentTransaction.Status.PENDING):
        raise ValidationError("وضعیت این تلاش پرداخت اجازه تأیید موفقیت را نمی‌دهد.")
    if PaymentTransaction.objects.filter(
        provider=payment.provider, provider_reference=reference
    ).exclude(pk=payment.pk).exists():
        raise ValidationError("شناسه پیگیری درگاه قبلاً برای پرداخت دیگری ثبت شده است.")
    if PaymentTransaction.objects.select_for_update().filter(
        order=order, status=PaymentTransaction.Status.PENDING
    ).exclude(pk=payment.pk).exists():
        raise ValidationError("برای این سفارش بیش از یک پرداخت در انتظار نتیجه وجود دارد؛ ابتدا باید وضعیت درگاه تطبیق داده شود.")
    if order.status != Order.Status.PENDING or payment.amount != order.total_amount or payment.currency != order.currency:
        raise ValidationError("مبلغ، واحد پول یا وضعیت سفارش با پرداخت تطابق ندارد.")

    PaymentTransaction.objects.filter(
        order=order, status=PaymentTransaction.Status.CREATED
    ).exclude(pk=payment.pk).update(
        status=PaymentTransaction.Status.EXPIRED,
        failure_reason="تلاش پرداخت دیگری برای این سفارش با موفقیت تأیید شد.",
        updated_at=timezone.now(),
    )
    payment.status = PaymentTransaction.Status.SUCCEEDED
    payment.provider_reference = reference
    payment.failure_reason = ""
    payment.save(update_fields=["status", "provider_reference", "failure_reason", "updated_at"])

    order.status = Order.Status.PAID
    order.save(update_fields=["status", "updated_at"])
    DiscountRedemption.objects.select_for_update().filter(
        target_type="marketplace_order",
        target_reference=str(order.public_id),
        status=DiscountRedemption.Status.RESERVED,
    ).update(status=DiscountRedemption.Status.CONSUMED)
    create_order_financial_entries(order)
    return payment


@transaction.atomic
def mark_seller_settlement_paid(settlement, payout_reference, actor):
    reference = str(payout_reference or "").strip()
    if not reference or len(reference) > 160:
        raise ValidationError({"payout_reference": "شناسه پیگیری انتقال وجه الزامی است."})
    settlement = SellerSettlement.objects.select_for_update().get(pk=settlement.pk)
    if settlement.status == SellerSettlement.Status.PAID:
        if settlement.payout_reference == reference:
            return settlement
        raise ValidationError("این تسویه قبلاً با شناسه دیگری ثبت شده است.")
    if settlement.status != SellerSettlement.Status.AVAILABLE:
        raise ValidationError("فقط مبالغ آماده تسویه قابل ثبت به‌عنوان پرداخت‌شده هستند.")
    settlement.status = SellerSettlement.Status.PAID
    settlement.payout_reference = reference
    settlement.paid_at = timezone.now()
    settlement.save(update_fields=["status", "payout_reference", "paid_at", "updated_at"])

    from apps.commercial.models import CommercialAuditLog
    CommercialAuditLog.objects.create(
        actor=actor,
        action="seller_settlement.paid",
        entity_type="seller_settlement",
        entity_id=str(settlement.public_id),
        before_data={"status": SellerSettlement.Status.AVAILABLE},
        after_data={
            "status": SellerSettlement.Status.PAID,
            "payout_reference": reference,
            "net_amount": settlement.net_amount,
            "currency": settlement.currency,
        },
    )
    from apps.notifications.models import Notification
    Notification.objects.create(
        recipient=settlement.seller.user,
        actor=actor,
        notification_type=Notification.Type.ORDER,
        title="تسویه فروش شما ثبت شد",
        body=f"مبلغ {settlement.net_amount} {settlement.currency} با شناسه پیگیری {reference} ثبت شد.",
        target_type="seller_settlement",
        target_id=str(settlement.public_id),
    )
    return settlement


def seller_settlement_totals(seller):
    rows = SellerSettlement.objects.filter(seller=seller)
    totals = {}
    for status_value, key in (
        (SellerSettlement.Status.ON_HOLD, "on_hold"),
        (SellerSettlement.Status.AVAILABLE, "available"),
        (SellerSettlement.Status.PAID, "paid"),
    ):
        for row in rows.filter(status=status_value).values("currency").annotate(total=Sum("net_amount")):
            totals.setdefault(row["currency"], {"on_hold": 0, "available": 0, "paid": 0})
            totals[row["currency"]][key] = row["total"] or 0
    return totals
