from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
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
