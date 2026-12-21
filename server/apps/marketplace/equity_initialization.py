from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import (
    PlatformAdminAccount, PlatformEquityConfiguration, PlatformEquityHolding,
    PlatformEquityInitializationProposal, PlatformEquityLedgerEntry,
)


def _primary_admins_for_update():
    admins = list(
        PlatformAdminAccount.objects.select_for_update()
        .filter(is_active=True).select_related("user").order_by("slot")
    )
    by_slot = {item.slot: item for item in admins}
    expected = {PlatformAdminAccount.Slot.FIRST, PlatformAdminAccount.Slot.SECOND}
    if set(by_slot) != expected:
        raise ValidationError("هر دو حساب مدیر اصلی باید فعال و تنظیم شده باشند.")
    return by_slot


def _require_primary_admin(actor):
    if not PlatformAdminAccount.objects.filter(user=actor, is_active=True).exists():
        raise PermissionDenied("این عملیات فقط برای دو مدیر اصلی پلتفرم مجاز است.")


def _share_count(value, field, *, allow_zero=False):
    if isinstance(value, bool):
        raise ValidationError({field: "تعداد سهام باید عدد صحیح باشد."})
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str) and value.strip().isdecimal():
        parsed = int(value.strip())
    else:
        raise ValidationError({field: "تعداد سهام باید عدد صحیح باشد."})
    minimum = 0 if allow_zero else 1
    if parsed < minimum:
        raise ValidationError({field: "تعداد سهام نامعتبر است."})
    return parsed


@transaction.atomic
def submit_equity_initialization_proposal(*, actor, total_shares, first_shares, second_shares, note=""):
    admins = _primary_admins_for_update()
    _require_primary_admin(actor)
    if PlatformEquityConfiguration.objects.select_for_update().filter(singleton_key="platform").exists():
        raise ValidationError("دفتر سهام قبلاً مقداردهی شده است.")

    total = _share_count(total_shares, "total_shares")
    first = _share_count(first_shares, "first_shares", allow_zero=True)
    second = _share_count(second_shares, "second_shares", allow_zero=True)
    if first + second != total:
        raise ValidationError({"shares": "مجموع سهم دو مدیر باید دقیقاً برابر کل سهام باشد."})

    if PlatformEquityInitializationProposal.objects.select_for_update().filter(
        status=PlatformEquityInitializationProposal.Status.PENDING
    ).exists():
        raise ValidationError("یک پیشنهاد مقداردهی اولیه در انتظار بررسی است.")
    return PlatformEquityInitializationProposal.objects.create(
        requested_by=actor, total_shares=total, first_shares=first,
        second_shares=second, note=str(note).strip()[:500],
    )


@transaction.atomic
def decide_equity_initialization_proposal(*, actor, proposal_id, decision, note=""):
    admins = _primary_admins_for_update()
    _require_primary_admin(actor)
    try:
        proposal = PlatformEquityInitializationProposal.objects.select_for_update().get(pk=proposal_id)
    except PlatformEquityInitializationProposal.DoesNotExist:
        raise ValidationError("پیشنهاد مقداردهی اولیه پیدا نشد.")
    if proposal.status != PlatformEquityInitializationProposal.Status.PENDING:
        raise ValidationError("این پیشنهاد قبلاً تعیین تکلیف شده است.")
    if proposal.requested_by_id == actor.pk:
        raise PermissionDenied("ثبت‌کننده پیشنهاد نمی‌تواند پیشنهاد خودش را تأیید یا رد کند.")
    requester_slot = next((slot for slot, admin in admins.items() if admin.user_id == proposal.requested_by_id), None)
    actor_slot = next((slot for slot, admin in admins.items() if admin.user_id == actor.pk), None)
    if requester_slot is None or actor_slot is None or requester_slot == actor_slot:
        raise PermissionDenied("تصمیم باید توسط مدیر اصلی دیگر ثبت شود.")
    if decision not in {"approved", "rejected"}:
        raise ValidationError({"decision": "تصمیم باید approved یا rejected باشد."})
    if PlatformEquityConfiguration.objects.select_for_update().filter(singleton_key="platform").exists():
        raise ValidationError("دفتر سهام قبلاً مقداردهی شده است.")
    now = timezone.now()
    if decision == "approved":
        configuration = PlatformEquityConfiguration.objects.create(
            singleton_key="platform", total_shares=proposal.total_shares, initialized_by=proposal.requested_by
        )
        first_user = admins[PlatformAdminAccount.Slot.FIRST].user
        second_user = admins[PlatformAdminAccount.Slot.SECOND].user
        PlatformEquityHolding.objects.create(user=first_user, shares=proposal.first_shares)
        PlatformEquityHolding.objects.create(user=second_user, shares=proposal.second_shares)
        for holder, shares in ((first_user, proposal.first_shares), (second_user, proposal.second_shares)):
            if shares:
                PlatformEquityLedgerEntry.objects.create(
                    holder=holder, actor=actor,
                    entry_type=PlatformEquityLedgerEntry.EntryType.INITIAL_ALLOCATION,
                    shares_delta=shares, balance_before=0, balance_after=shares,
                    note="تخصیص اولیه دفتر سهام پس از تأیید مدیر دوم",
                )
        total = sum(PlatformEquityHolding.objects.values_list("shares", flat=True))
        if total != configuration.total_shares:
            raise ValidationError("مجموع سهام با تعداد کل سهام برابر نیست.")
        proposal.status = PlatformEquityInitializationProposal.Status.APPROVED
    else:
        proposal.status = PlatformEquityInitializationProposal.Status.REJECTED
    proposal.decided_by = actor
    proposal.decided_at = now
    proposal.decision_note = str(note).strip()[:1000]
    proposal.save(update_fields=["status", "decided_by", "decided_at", "decision_note"])
    return proposal
