from decimal import Decimal, ROUND_HALF_UP
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from .models import CommissionRule, DiscountCode, DiscountRedemption


def current_commission(scope, category="default", at=None):
    at = at or timezone.now()
    return CommissionRule.objects.filter(
        scope=scope, category=category, effective_at__lte=at
    ).order_by("-effective_at", "-created_at").first()


def calculate_commission(amount, scope="marketplace", category="default", at=None):
    rule = current_commission(scope, category, at)
    if not rule and category != "default":
        rule = current_commission(scope, "default", at)
    rate = rule.rate_percent if rule else Decimal("0.00")
    fee = int((Decimal(amount) * rate / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return rule, rate, fee


@transaction.atomic
def validate_and_reserve_discount(code_text, user, scope, amount, currency, target_type, target_reference):
    code_text = str(code_text or "").strip().upper()
    if not code_text:
        return None, 0, amount
    code = DiscountCode.objects.select_for_update().filter(code=code_text).first()
    now = timezone.now()
    if not code or not code.is_active or code.starts_at > now or (code.expires_at and code.expires_at <= now):
        raise ValidationError({"discount_code": "کد تخفیف معتبر یا فعال نیست."})
    if code.scope not in (scope, DiscountCode.Scope.BOTH):
        raise ValidationError({"discount_code": "این کد برای این نوع خرید قابل استفاده نیست."})
    if code.currency != currency:
        raise ValidationError({"discount_code": "واحد پول کد تخفیف با خرید یکسان نیست."})
    if amount < code.min_order_amount:
        raise ValidationError({"discount_code": "مبلغ خرید به حداقل لازم برای استفاده از کد نرسیده است."})
    if code.max_redemptions is not None and code.redemptions.exclude(status=DiscountRedemption.Status.RELEASED).count() >= code.max_redemptions:
        raise ValidationError({"discount_code": "ظرفیت استفاده از این کد تکمیل شده است."})
    user_uses = code.redemptions.filter(user=user).exclude(status=DiscountRedemption.Status.RELEASED).count()
    if user_uses >= code.max_per_user:
        raise ValidationError({"discount_code": "سقف استفاده شما از این کد به پایان رسیده است."})
    if code.discount_type == DiscountCode.DiscountType.PERCENT:
        discount = int((Decimal(amount) * code.value / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    else:
        discount = min(amount, int(code.value))
    discount = max(0, min(amount, discount))
    final_amount = amount - discount
    redemption = DiscountRedemption.objects.create(
        discount_code=code, user=user, target_type=target_type,
        target_reference=str(target_reference), original_amount=amount,
        discount_amount=discount, final_amount=final_amount,
    )
    return redemption, discount, final_amount


@transaction.atomic
def record_commission_charge(*, scope, category="default", target_type, target_reference,
                             base_amount, currency="IRR", assessed_at=None,
                             rule_snapshot=None, rate_snapshot=None, amount_snapshot=None):
    """Create one immutable commission snapshot for a completed/chargeable event.

    Call this only when the underlying financial event is actually committed.
    Replays return the original snapshot; they never reprice it with today's rate.
    """
    from .models import CommissionCharge

    target_type = str(target_type).strip().lower()
    target_reference = str(target_reference).strip()
    currency = str(currency).strip().upper()
    if not target_type or len(target_type) > 40 or not target_reference or len(target_reference) > 100:
        raise ValidationError("شناسه رویداد مالی برای ثبت کمیسیون معتبر نیست.")
    if len(currency) != 3:
        raise ValidationError({"currency": "واحد پول باید کد سه‌حرفی باشد."})
    try:
        base_amount = int(base_amount)
    except (TypeError, ValueError):
        raise ValidationError({"base_amount": "مبلغ پایه معتبر نیست."})
    if base_amount < 0:
        raise ValidationError({"base_amount": "مبلغ پایه نمی‌تواند منفی باشد."})

    assessed_at = assessed_at or timezone.now()
    existing = CommissionCharge.objects.select_for_update().filter(
        scope=scope, target_type=target_type, target_reference=target_reference
    ).first()
    if existing:
        if existing.base_amount != base_amount or existing.currency != currency:
            raise ValidationError("این رویداد قبلاً با مبلغ دیگری ثبت شده و قابل محاسبه مجدد نیست.")
        if existing.allocation_status != CommissionCharge.AllocationStatus.ALLOCATED:
            _attempt_commission_allocation(existing)
            existing.refresh_from_db()
        return existing

    if rate_snapshot is not None or amount_snapshot is not None or rule_snapshot is not None:
        if rate_snapshot is None or amount_snapshot is None:
            raise ValidationError("برای ثبت تصویر مالی باید نرخ و مبلغ کمیسیون هر دو مشخص باشند.")
        rate = Decimal(str(rate_snapshot))
        fee = int(amount_snapshot)
        if rate < 0 or rate > 100 or fee < 0:
            raise ValidationError("تصویر نرخ یا مبلغ کمیسیون معتبر نیست.")
        expected_fee = int((Decimal(base_amount) * rate / Decimal("100")).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        ))
        if fee != expected_fee:
            raise ValidationError("مبلغ کمیسیون با نرخ و مبلغ پایه تصویر مالی تطابق ندارد.")
        rule = rule_snapshot
    else:
        rule, rate, fee = calculate_commission(
            base_amount, scope=scope, category=category, at=assessed_at
        )
    try:
        # The unique constraint is the final idempotency guard when two requests
        # race and both observe that the target has not been recorded yet.
        with transaction.atomic():
            charge = CommissionCharge.objects.create(
                rule=rule, scope=scope, category=category, target_type=target_type,
                target_reference=target_reference, currency=currency,
                base_amount=base_amount, rate_percent=rate,
                commission_amount=fee, assessed_at=assessed_at,
            )
    except IntegrityError:
        existing = CommissionCharge.objects.select_for_update().filter(
            scope=scope, target_type=target_type, target_reference=target_reference
        ).first()
        if existing is None:
            raise
        if existing.base_amount != base_amount or existing.currency != currency:
            raise ValidationError("این رویداد قبلاً با مبلغ دیگری ثبت شده و قابل محاسبه مجدد نیست.")
        return existing
    _attempt_commission_allocation(charge)
    charge.refresh_from_db()
    return charge


@transaction.atomic
def allocate_commission_to_managers(charge):
    """Snapshot the complete ownership table for a commission charge."""
    from .models import (
        PlatformManagerAccount, EquityHolder, ManagerCommissionAllocation,
        EquityHolderCommissionAllocation, CommissionCharge,
    )
    from decimal import Decimal, ROUND_HALF_UP

    manager_rows = ManagerCommissionAllocation.objects.filter(commission_charge=charge)
    holder_rows = EquityHolderCommissionAllocation.objects.filter(commission_charge=charge)
    if manager_rows.exists() or holder_rows.exists():
        from django.db.models import Sum
        allocated_total = (
            manager_rows.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        ) + (
            holder_rows.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        )
        if allocated_total != Decimal(charge.commission_amount).quantize(Decimal("0.01")):
            raise ValidationError("تخصیص قبلی کمیسیون ناقص است و به تطبیق دستی نیاز دارد.")
        CommissionCharge.objects.filter(pk=charge.pk).update(
            allocation_status=CommissionCharge.AllocationStatus.ALLOCATED,
            allocation_error="",
            allocation_attempted_at=timezone.now(),
        )
        return

    if charge.commission_amount == 0:
        CommissionCharge.objects.filter(pk=charge.pk).update(
            allocation_status=CommissionCharge.AllocationStatus.ALLOCATED,
            allocation_error="",
            allocation_attempted_at=timezone.now(),
        )
        return

    managers = list(PlatformManagerAccount.objects.select_for_update().filter(
        equity_percent__gt=0
    ).order_by("pk"))
    holders = list(EquityHolder.objects.select_for_update().filter(
        equity_percent__gt=0
    ).order_by("pk"))
    owners = [("manager", owner) for owner in managers] + [("holder", owner) for owner in holders]
    if not owners:
        raise ValidationError("هیچ مالک فعالی برای دریافت سهم کمیسیون ثبت نشده است.")

    total_percent = sum((owner.equity_percent for _, owner in owners), Decimal("0"))
    if total_percent != Decimal("100.00"):
        raise ValidationError(
            f"تقسیم کمیسیون متوقف شد؛ مجموع مالکیت ثبت‌شده باید دقیقاً ۱۰۰٪ باشد (اکنون {total_percent}٪ است)."
        )

    remaining = Decimal(charge.commission_amount).quantize(Decimal("0.01"))
    for index, (owner_type, owner) in enumerate(owners):
        share = owner.equity_percent
        if index == len(owners) - 1:
            amount = remaining
        else:
            amount = (Decimal(charge.commission_amount) * share / Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            amount = min(amount, remaining)
        if amount > 0:
            if owner_type == "manager":
                ManagerCommissionAllocation.objects.create(
                    commission_charge=charge, manager=owner, share_percent=share,
                    amount=amount, currency=charge.currency,
                )
            else:
                EquityHolderCommissionAllocation.objects.create(
                    commission_charge=charge, holder=owner, share_percent=share,
                    amount=amount, currency=charge.currency,
                )
            remaining -= amount

    if remaining != Decimal("0.00"):
        raise ValidationError("تخصیص کمیسیون کامل نشد؛ عملیات مالی لغو شد.")
    CommissionCharge.objects.filter(pk=charge.pk).update(
        allocation_status=CommissionCharge.AllocationStatus.ALLOCATED,
        allocation_error="",
        allocation_attempted_at=timezone.now(),
    )


def _attempt_commission_allocation(charge):
    """Keep the financial charge even when ownership allocation needs repair."""
    from .models import CommissionCharge
    try:
        with transaction.atomic():
            from .models import CommissionCharge
            locked_charge = CommissionCharge.objects.select_for_update().get(pk=charge.pk)
            if locked_charge.allocation_status == CommissionCharge.AllocationStatus.ALLOCATED:
                return True
            allocate_commission_to_managers(locked_charge)
    except ValidationError as exc:
        CommissionCharge.objects.filter(pk=charge.pk).update(
            allocation_status=CommissionCharge.AllocationStatus.BLOCKED,
            allocation_error=str(exc)[:500],
            allocation_attempted_at=timezone.now(),
        )
        return False
    return True


@transaction.atomic
def retry_pending_commission_allocations(*, limit=100):
    """Retry blocked commission allocations after the ownership register is corrected."""
    from .models import CommissionCharge
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
        raise ValueError("limit must be an integer between 1 and 500")
    pending = list(CommissionCharge.objects.filter(
        allocation_status__in=[
            CommissionCharge.AllocationStatus.PENDING,
            CommissionCharge.AllocationStatus.BLOCKED,
        ]
    ).order_by("created_at")[:limit])
    allocated = 0
    blocked = 0
    for charge in pending:
        if _attempt_commission_allocation(charge):
            allocated += 1
        else:
            blocked += 1
    return {"checked": len(pending), "allocated": allocated, "blocked": blocked}


@transaction.atomic
def allocate_salary_expense_to_owners(expense):
    """Snapshot an approved payroll expense against ownership at approval time."""
    from .models import (
        PlatformManagerAccount, EquityHolder, EmployeeSalaryExpenseAllocation,
        CommissionCharge, ManagerCommissionPayoutRequest,
    )
    existing = EmployeeSalaryExpenseAllocation.objects.filter(expense=expense).exists()
    if existing:
        return
    managers = list(PlatformManagerAccount.objects.select_for_update().filter(
        equity_percent__gt=0
    ).order_by("pk"))
    holders = list(EquityHolder.objects.select_for_update().filter(
        equity_percent__gt=0
    ).order_by("pk"))
    # Salary is paid before ownership distributions. Do not approve payroll
    # against future income or money already paid/reserved for manager withdrawals.
    from django.db.models import Sum
    commission_total = CommissionCharge.objects.filter(currency=expense.currency).aggregate(
        total=Sum("commission_amount")
    )["total"] or Decimal("0.00")
    payroll_total = EmployeeSalaryExpenseAllocation.objects.filter(currency=expense.currency).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")
    payout_total = ManagerCommissionPayoutRequest.objects.filter(
        currency=expense.currency,
        status__in=[
            ManagerCommissionPayoutRequest.Status.PENDING,
            ManagerCommissionPayoutRequest.Status.PROCESSING,
            ManagerCommissionPayoutRequest.Status.PAID,
        ],
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    available_for_payroll = commission_total - payroll_total - payout_total
    if Decimal(expense.amount) > available_for_payroll:
        raise ValidationError(
            f"بودجه حقوق کافی نیست؛ پس از حقوق‌های قبلی و برداشت‌های مدیران، "
            f"حداکثر {max(Decimal('0.00'), available_for_payroll)} {expense.currency} باقی مانده است."
        )
    owners = [("manager", owner) for owner in managers] + [("holder", owner) for owner in holders]
    total_percent = sum((owner.equity_percent for _, owner in owners), Decimal("0"))
    if total_percent != Decimal("100.00"):
        raise ValidationError(
            f"تخصیص حقوق متوقف شد؛ مجموع مالکیت باید دقیقاً ۱۰۰٪ باشد (اکنون {total_percent}٪ است)."
        )
    remaining = Decimal(expense.amount).quantize(Decimal("0.01"))
    for index, (owner_type, owner) in enumerate(owners):
        amount = remaining if index == len(owners) - 1 else (
            Decimal(expense.amount) * owner.equity_percent / Decimal("100")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        amount = min(amount, remaining)
        EmployeeSalaryExpenseAllocation.objects.create(
            expense=expense,
            manager=owner if owner_type == "manager" else None,
            holder=owner if owner_type == "holder" else None,
            share_percent=owner.equity_percent,
            amount=amount,
            currency=expense.currency,
        )
        remaining -= amount
    if remaining != Decimal("0.00"):
        raise ValidationError("تخصیص هزینه حقوق کامل نشد؛ عملیات لغو شد.")


@transaction.atomic
def finalize_manager_commission_payout(payout, *, succeeded, provider_reference="", failure_reason="", verified=False):
    """Finalize a payout only from a trusted bank/provider adapter callback."""
    from .models import ManagerCommissionPayoutRequest
    if verified is not True:
        raise ValidationError("تغییر وضعیت پرداخت فقط پس از اعتبارسنجی پاسخ سرویس بانکی مجاز است.")
    row = ManagerCommissionPayoutRequest.objects.select_for_update().get(pk=payout.pk)
    if row.status not in (ManagerCommissionPayoutRequest.Status.PENDING, ManagerCommissionPayoutRequest.Status.PROCESSING):
        if succeeded and row.status == ManagerCommissionPayoutRequest.Status.PAID and row.provider_reference == provider_reference:
            return row
        raise ValidationError("وضعیت فعلی درخواست اجازه نهایی‌سازی ندارد.")
    if succeeded:
        reference = str(provider_reference or "").strip()
        if not reference or len(reference) > 160:
            raise ValidationError({"provider_reference": "شناسه پیگیری معتبر بانک الزامی است."})
        reused = ManagerCommissionPayoutRequest.objects.filter(
            provider_reference=reference,
        ).exclude(pk=row.pk).exists()
        if reused:
            raise ValidationError({"provider_reference": "این شناسه پیگیری قبلاً برای درخواست برداشت دیگری ثبت شده است."})
        row.status = ManagerCommissionPayoutRequest.Status.PAID
        row.provider_reference = reference
        row.failure_reason = ""
    else:
        reason = str(failure_reason or "پرداخت توسط سرویس بانکی انجام نشد.").strip()
        row.status = ManagerCommissionPayoutRequest.Status.FAILED
        row.failure_reason = reason[:500]
        row.provider_reference = str(provider_reference or "")[:160]
    row.processed_at = timezone.now()
    row.save(update_fields=["status", "provider_reference", "failure_reason", "processed_at", "updated_at"])
    return row
