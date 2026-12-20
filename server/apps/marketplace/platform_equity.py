from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import (
    PlatformAdminAccount, PlatformEquityConfiguration, PlatformEquityHolding,
    PlatformEquityTransferRequest, PlatformEquityDecision,
)


def _require_primary_admin(user):
    account = PlatformAdminAccount.objects.filter(user=user, is_active=True).first()
    if account is None:
        raise PermissionDenied("این عملیات فقط برای دو مدیر اصلی پلتفرم مجاز است.")
    return account


@transaction.atomic
def initialize_platform_equity(*, actor, total_shares, first_shares, second_shares):
    _require_primary_admin(actor)
    try:
        total_shares, first_shares, second_shares = int(total_shares), int(first_shares), int(second_shares)
    except (TypeError, ValueError):
        raise ValidationError({"shares": "تعداد سهام باید عدد صحیح باشد."})
    if total_shares <= 0:
        raise ValidationError({"total_shares": "تعداد کل سهام باید بیشتر از صفر باشد."})
    if first_shares < 0 or second_shares < 0:
        raise ValidationError({"shares": "تعداد سهام نمی‌تواند منفی باشد."})
    if first_shares + second_shares != total_shares:
        raise ValidationError({"shares": "مجموع سهام دو مدیر باید دقیقاً با تعداد کل سهام برابر باشد."})

    admins = {
        item.slot: item for item in PlatformAdminAccount.objects.select_for_update()
        .filter(is_active=True).select_related("user")
    }
    if set(admins) != {PlatformAdminAccount.Slot.FIRST, PlatformAdminAccount.Slot.SECOND}:
        raise ValidationError("هر دو حساب مدیر اصلی باید فعال و تنظیم شده باشند.")
    if PlatformEquityConfiguration.objects.filter(singleton_key="platform").exists():
        raise ValidationError("جدول سهام پلتفرم قبلاً مقداردهی اولیه شده و قابل بازنویسی نیست.")

    configuration = PlatformEquityConfiguration.objects.create(
        singleton_key="platform", total_shares=total_shares, initialized_by=actor
    )
    PlatformEquityHolding.objects.create(user=admins[PlatformAdminAccount.Slot.FIRST].user, shares=first_shares)
    PlatformEquityHolding.objects.create(user=admins[PlatformAdminAccount.Slot.SECOND].user, shares=second_shares)
    return configuration


@transaction.atomic
def submit_platform_equity_transfer(*, actor, target_user_id, shares, note=""):
    _require_primary_admin(actor)
    try:
        shares = int(shares)
    except (TypeError, ValueError):
        raise ValidationError({"shares": "تعداد سهام باید عدد صحیح باشد."})
    if shares <= 0:
        raise ValidationError({"shares": "تعداد سهام باید بیشتر از صفر باشد."})
    try:
        configuration = PlatformEquityConfiguration.objects.select_for_update().get(singleton_key="platform")
    except PlatformEquityConfiguration.DoesNotExist:
        raise ValidationError("ابتدا باید جدول سهام پلتفرم مقداردهی اولیه شود.")
    source_holding = PlatformEquityHolding.objects.select_for_update().filter(user=actor).first()
    if source_holding is None:
        raise ValidationError({"shares": "برای حساب مدیر موجودی سهام ثبت نشده است."})
    # Pending requests reserve shares so several unapproved transfers cannot
    # promise the same balance more than once.
    already_reserved = sum(
        PlatformEquityTransferRequest.objects.filter(
            from_holder=actor, status=PlatformEquityTransferRequest.Status.PENDING
        ).values_list("shares", flat=True)
    )
    available_shares = source_holding.shares - already_reserved
    if shares > available_shares:
        raise ValidationError({
            "shares": f"سهام قابل انتقال پس از کسر درخواست‌های در انتظار: {max(available_shares, 0)}"
        })
    User = get_user_model()
    try:
        target = User.objects.get(pk=target_user_id, is_active=True)
    except (User.DoesNotExist, TypeError, ValueError):
        raise ValidationError({"target_user_id": "حساب مقصد فعال پیدا نشد."})
    if target.pk == actor.pk:
        raise ValidationError({"target_user_id": "انتقال سهام به خود مدیر مجاز نیست."})
    return PlatformEquityTransferRequest.objects.create(
        from_holder=actor, to_holder=target, shares=shares,
        requested_by=actor, note=str(note).strip()[:500],
    )


@transaction.atomic
def decide_platform_equity_transfer(*, actor, request_id, decision, note=""):
    _require_primary_admin(actor)
    if decision not in {"approved", "rejected"}:
        raise ValidationError({"decision": "تصمیم باید approved یا rejected باشد."})
    # Lock the singleton first so all share-balance mutations serialize.
    try:
        configuration = PlatformEquityConfiguration.objects.select_for_update().get(singleton_key="platform")
    except PlatformEquityConfiguration.DoesNotExist:
        raise ValidationError("جدول سهام پلتفرم هنوز مقداردهی اولیه نشده است.")
    try:
        transfer = PlatformEquityTransferRequest.objects.select_for_update().get(pk=request_id)
    except PlatformEquityTransferRequest.DoesNotExist:
        raise ValidationError("درخواست انتقال سهام پیدا نشد.")
    if transfer.status != PlatformEquityTransferRequest.Status.PENDING:
        raise ValidationError("این درخواست قبلاً تعیین تکلیف شده است.")
    if transfer.requested_by_id == actor.pk:
        raise PermissionDenied("مدیر ثبت‌کننده درخواست نمی‌تواند درخواست خودش را تأیید یا رد کند.")
    requester_slot = PlatformAdminAccount.objects.filter(
        user_id=transfer.requested_by_id, is_active=True
    ).values_list("slot", flat=True).first()
    actor_slot = PlatformAdminAccount.objects.filter(
        user=actor, is_active=True
    ).values_list("slot", flat=True).first()
    if not requester_slot or not actor_slot or requester_slot == actor_slot:
        raise PermissionDenied("تصمیم باید توسط مدیر اصلی دیگر ثبت شود.")

    now = timezone.now()
    if decision == "approved":
        holdings = {
            item.user_id: item for item in PlatformEquityHolding.objects.select_for_update()
            .filter(user_id__in=[transfer.from_holder_id, transfer.to_holder_id]).order_by("user_id")
        }
        source = holdings.get(transfer.from_holder_id)
        if source is None or source.shares < transfer.shares:
            raise ValidationError("موجودی سهام انتقال‌دهنده دیگر برای این درخواست کافی نیست.")
        target = holdings.get(transfer.to_holder_id)
        if target is None:
            target = PlatformEquityHolding.objects.create(user_id=transfer.to_holder_id, shares=0)
        source.shares -= transfer.shares
        target.shares += transfer.shares
        source.save(update_fields=["shares", "updated_at"])
        target.save(update_fields=["shares", "updated_at"])
        transfer.status = PlatformEquityTransferRequest.Status.APPROVED
        decision_code = "approved"
    else:
        transfer.status = PlatformEquityTransferRequest.Status.REJECTED
        decision_code = "rejected"

    transfer.decided_by = actor
    transfer.decision_note = str(note).strip()[:1000]
    transfer.reviewed_at = now
    transfer.save(update_fields=["status", "decided_by", "decision_note", "reviewed_at"])
    PlatformEquityDecision.objects.create(
        request=transfer, actor=actor, decision=decision_code, note=transfer.decision_note
    )
    # A final invariant check protects against accidental ledger drift.
    total = sum(PlatformEquityHolding.objects.values_list("shares", flat=True))
    if total != configuration.total_shares:
        raise ValidationError("مجموع سهام پس از عملیات با تعداد کل سهام برابر نیست.")
    return transfer
