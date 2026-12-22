from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import (
    PlatformAdminAccount, PlatformEquityConfiguration, PlatformEquityHolding,
    PlatformEquityTransferRequest, PlatformEquityDecision, PlatformEquityLedgerEntry,
)


def _require_admin(actor):
    account = PlatformAdminAccount.objects.filter(user=actor, is_active=True).first()
    if account is None:
        raise PermissionDenied("این عملیات فقط برای دو مدیر اصلی پلتفرم مجاز است.")
    return account


def _admin_slots_locked():
    rows = list(PlatformAdminAccount.objects.select_for_update().filter(is_active=True).select_related("user"))
    slots = {row.slot: row for row in rows}
    if set(slots) != {PlatformAdminAccount.Slot.FIRST, PlatformAdminAccount.Slot.SECOND}:
        raise ValidationError("هر دو حساب مدیر اصلی باید فعال و تنظیم شده باشند.")
    return slots


def _positive_integer(value, field):
    if isinstance(value, bool):
        raise ValidationError({field: "مقدار باید عدد صحیح مثبت باشد."})
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValidationError({field: "مقدار باید عدد صحیح مثبت باشد."})
    if str(parsed) != str(value).strip() or parsed <= 0:
        raise ValidationError({field: "مقدار باید عدد صحیح مثبت باشد."})
    return parsed


@transaction.atomic
def submit_platform_equity_transfer(*, actor, target_user_id, shares, note=""):
    _admin_slots_locked()
    _require_admin(actor)
    shares = _positive_integer(shares, "shares")
    try:
        config = PlatformEquityConfiguration.objects.select_for_update().get(singleton_key="platform")
    except PlatformEquityConfiguration.DoesNotExist:
        raise ValidationError("ابتدا باید دفتر سهام با تأیید هر دو مدیر مقداردهی شود.")
    source = PlatformEquityHolding.objects.select_for_update().filter(user=actor).first()
    if source is None:
        raise ValidationError("برای حساب مدیر درخواست‌کننده موجودی سهام ثبت نشده است.")
    reserved = sum(PlatformEquityTransferRequest.objects.filter(
        from_holder=actor, status=PlatformEquityTransferRequest.Status.PENDING
    ).values_list("shares", flat=True))
    if shares > source.shares - reserved:
        raise ValidationError({"shares": "موجودی قابل انتقال پس از کسر درخواست‌های در انتظار کافی نیست."})
    User = get_user_model()
    try:
        target = User.objects.get(pk=target_user_id, is_active=True)
    except (User.DoesNotExist, TypeError, ValueError):
        raise ValidationError({"target_user_id": "حساب مقصد فعال پیدا نشد."})
    if target.pk == actor.pk:
        raise ValidationError({"target_user_id": "انتقال سهام به خود امکان‌پذیر نیست."})
    return PlatformEquityTransferRequest.objects.create(
        from_holder=actor, to_holder=target, requested_by=actor,
        shares=shares, note=str(note).strip()[:500],
    )


@transaction.atomic
def decide_platform_equity_transfer(*, actor, request_id, decision, note=""):
    admins = _admin_slots_locked()
    actor_account = _require_admin(actor)
    if decision not in {"approved", "rejected"}:
        raise ValidationError({"decision": "تصمیم باید approved یا rejected باشد."})
    try:
        config = PlatformEquityConfiguration.objects.select_for_update().get(singleton_key="platform")
        transfer = PlatformEquityTransferRequest.objects.select_for_update().get(pk=request_id)
    except PlatformEquityConfiguration.DoesNotExist:
        raise ValidationError("دفتر سهام مقداردهی نشده است.")
    except PlatformEquityTransferRequest.DoesNotExist:
        raise ValidationError("درخواست انتقال پیدا نشد.")
    if transfer.status != PlatformEquityTransferRequest.Status.PENDING:
        raise ValidationError("این درخواست قبلاً تعیین تکلیف شده است.")
    if transfer.requested_by_id == actor.pk:
        raise PermissionDenied("مدیر ثبت‌کننده نمی‌تواند درخواست خودش را بررسی کند.")
    requester_slot = next((slot for slot, item in admins.items() if item.user_id == transfer.requested_by_id), None)
    if requester_slot is None or requester_slot == actor_account.slot:
        raise PermissionDenied("تصمیم باید توسط مدیر اصلی دیگر ثبت شود.")

    now = timezone.now()
    if decision == "approved":
        holdings = {
            item.user_id: item for item in PlatformEquityHolding.objects.select_for_update()
            .filter(user_id__in=[transfer.from_holder_id, transfer.to_holder_id]).order_by("user_id")
        }
        source = holdings.get(transfer.from_holder_id)
        if source is None or source.shares < transfer.shares:
            raise ValidationError("موجودی انتقال‌دهنده برای این درخواست کافی نیست.")
        target = holdings.get(transfer.to_holder_id)
        if target is None:
            target = PlatformEquityHolding.objects.create(user_id=transfer.to_holder_id, shares=0)
        source_before = source.shares
        target_before = target.shares
        source.shares -= transfer.shares
        target.shares += transfer.shares
        source.save(update_fields=["shares", "updated_at"])
        target.save(update_fields=["shares", "updated_at"])
        PlatformEquityLedgerEntry.objects.create(
            holder=source.user, actor=actor, transfer=transfer,
            entry_type=PlatformEquityLedgerEntry.EntryType.TRANSFER_OUT,
            shares_delta=-transfer.shares, balance_before=source_before,
            balance_after=source.shares, note=transfer.decision_note,
        )
        PlatformEquityLedgerEntry.objects.create(
            holder=target.user, actor=actor, transfer=transfer,
            entry_type=PlatformEquityLedgerEntry.EntryType.TRANSFER_IN,
            shares_delta=transfer.shares, balance_before=target_before,
            balance_after=target.shares, note=transfer.decision_note,
        )
        transfer.status = PlatformEquityTransferRequest.Status.APPROVED
    else:
        transfer.status = PlatformEquityTransferRequest.Status.REJECTED
    transfer.decided_by = actor
    transfer.decision_note = str(note).strip()[:1000]
    transfer.reviewed_at = now
    transfer.save(update_fields=["status", "decided_by", "decision_note", "reviewed_at"])
    PlatformEquityDecision.objects.create(
        request=transfer, actor=actor, decision=decision, note=transfer.decision_note
    )
    if sum(PlatformEquityHolding.objects.values_list("shares", flat=True)) != config.total_shares:
        raise ValidationError("جمع موجودی‌های دفتر سهام با کل سهام برابر نیست.")
    return transfer
