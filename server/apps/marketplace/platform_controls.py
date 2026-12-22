from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import ValidationError, PermissionDenied

from .models import (
    PlatformChangeRequest, PlatformChangeDecision, PlatformCommissionRule,
    PlatformSubscriptionPlan, StoreDiscountCode, SellerProfile,
    PlatformAdminAccount, PlatformAdminGrant,
)


PERMISSIONS = {
    PlatformChangeRequest.Category.COMMISSION: (
        "marketplace.submit_commission_change",
        "marketplace.approve_commission_change",
    ),
    PlatformChangeRequest.Category.SUBSCRIPTION: (
        "marketplace.submit_subscription_change",
        "marketplace.approve_subscription_change",
    ),
    PlatformChangeRequest.Category.PLATFORM_DISCOUNT: (
        "marketplace.submit_platform_discount_change",
        "marketplace.approve_platform_discount_change",
    ),
}


def is_platform_admin_user(user):
    """Only the two canonical primary accounts are platform administrators."""
    if not getattr(user, "is_authenticated", False):
        return False
    return PlatformAdminAccount.objects.filter(user=user, is_active=True).exists()


def has_platform_permission(user, permission):
    """Primary admins have full access; delegated staff receive only explicit grants."""
    if not getattr(user, "is_authenticated", False):
        return False
    if is_platform_admin_user(user):
        return True
    return PlatformAdminGrant.objects.filter(
        user=user, permission_code=permission, revoked_at__isnull=True
    ).exists()


def has_platform_admin_mfa(request):
    auth = getattr(request, "auth", None)
    return bool(auth is not None and auth.get("platform_admin_mfa") is True)


def require_platform_admin_mfa(request):
    if not is_platform_admin_user(request.user):
        raise PermissionDenied("فقط دو مدیر اصلی پلتفرم به این بخش دسترسی دارند.")
    if not has_platform_admin_mfa(request):
        raise PermissionDenied("برای این عملیات، ورود دومرحله‌ای مدیر اصلی الزامی است.")


def _require_permission(user, permission):
    if not has_platform_permission(user, permission):
        raise PermissionDenied("مجوز انجام این عملیات را ندارید.")


@transaction.atomic
def grant_platform_admin_permission(*, actor, target, permission_code, note=""):
    if not PlatformAdminAccount.objects.filter(user=actor, is_active=True).exists():
        raise PermissionDenied("فقط یکی از دو مدیر اصلی می‌تواند دسترسی واگذار کند.")
    valid_codes = {choice for choice, _ in PlatformAdminGrant.Permission.choices}
    if permission_code not in valid_codes:
        raise ValidationError({"permission_code": "مجوز انتخاب‌شده معتبر نیست."})
    if PlatformAdminAccount.objects.filter(user=target).exists():
        raise ValidationError("مدیران اصلی دسترسی کامل دارند و نیازی به واگذاری مجوز ندارند.")
    if not target.is_active or not target.has_usable_password() or not target.phone_verified or not target.phone_number:
        raise ValidationError("مسئول واگذارشده باید حساب فعال، رمز عبور و شماره تلفن تأییدشده داشته باشد.")
    grant, created = PlatformAdminGrant.objects.get_or_create(
        user=target, permission_code=permission_code, revoked_at__isnull=True,
        defaults={"granted_by": actor, "note": str(note)[:500]},
    )
    if not created:
        raise ValidationError("این دسترسی از قبل فعال است.")
    return grant


@transaction.atomic
def revoke_platform_admin_permission(*, actor, grant_id, note=""):
    if not PlatformAdminAccount.objects.filter(user=actor, is_active=True).exists():
        raise PermissionDenied("فقط یکی از دو مدیر اصلی می‌تواند دسترسی را لغو کند.")
    try:
        grant = PlatformAdminGrant.objects.select_for_update().get(
            pk=grant_id, revoked_at__isnull=True
        )
    except PlatformAdminGrant.DoesNotExist:
        raise ValidationError("دسترسی فعال پیدا نشد.")
    grant.revoked_by = actor
    grant.revoked_at = timezone.now()
    suffix = (" | لغو: " + str(note)[:350]) if note else ""
    grant.note = (grant.note + suffix)[:500]
    grant.save(update_fields=["revoked_by", "revoked_at", "note"])
    return grant


def _date(value, field):
    parsed = parse_datetime(value) if isinstance(value, str) else value
    if parsed is None:
        raise ValidationError({field: "تاریخ معتبر و دارای منطقه زمانی لازم است."})
    if timezone.is_naive(parsed):
        raise ValidationError({field: "تاریخ باید منطقه زمانی داشته باشد."})
    return parsed


def _validate_payload(category, action, payload):
    if not isinstance(payload, dict):
        raise ValidationError({"payload": "اطلاعات درخواست باید یک شیء معتبر باشد."})
    if action not in {"create", "update", "cancel"}:
        raise ValidationError({"action": "نوع عملیات پشتیبانی نمی‌شود."})
    if category == PlatformChangeRequest.Category.COMMISSION:
        if action != "create":
            raise ValidationError({"action": "برای تغییر پورسانت، نسخه جدید ثبت کنید."})
        scope = payload.get("scope")
        if scope not in {"global", "category", "seller"}:
            raise ValidationError({"scope": "دامنه پورسانت معتبر نیست."})
        try:
            rate = int(payload.get("rate_bps"))
        except (TypeError, ValueError):
            raise ValidationError({"rate_bps": "نرخ پورسانت باید عدد صحیح برحسب صدم درصد باشد."})
        if rate < 0 or rate > 10000:
            raise ValidationError({"rate_bps": "نرخ باید بین صفر تا ۱۰۰۰۰ واحد پایه باشد."})
        if scope == "category" and not payload.get("category_key"):
            raise ValidationError({"category_key": "شناسه دسته‌بندی لازم است."})
        if scope == "seller" and not payload.get("seller_id"):
            raise ValidationError({"seller_id": "شناسه فروشگاه لازم است."})
        basis = payload.get("commission_basis")
        if basis not in ("seller_gross", "customer_paid"):
            raise ValidationError({"commission_basis": "انتخاب صریح مبنای محاسبه پورسانت الزامی است."})
        _date(payload.get("effective_from"), "effective_from")
    elif category == PlatformChangeRequest.Category.SUBSCRIPTION:
        if action != "create":
            raise ValidationError({"action": "برای تغییر اشتراک، نسخه جدید ثبت کنید."})
        required = ("code", "title", "price_amount", "duration_days", "effective_from")
        missing = [key for key in required if key not in payload]
        if missing:
            raise ValidationError({"payload": "فیلدهای لازم: " + ", ".join(missing)})
        try:
            price_amount = int(payload["price_amount"])
            duration_days = int(payload["duration_days"])
        except (TypeError, ValueError):
            raise ValidationError({"payload": "قیمت و مدت اشتراک باید عدد صحیح باشند."})
        if price_amount < 0 or duration_days <= 0:
            raise ValidationError({"payload": "قیمت نمی‌تواند منفی و مدت باید مثبت باشد."})
        _date(payload["effective_from"], "effective_from")
    elif category == PlatformChangeRequest.Category.PLATFORM_DISCOUNT:
        if action == "create":
            required = ("code", "discount_type", "value", "starts_at", "ends_at")
            missing = [key for key in required if key not in payload]
            if missing:
                raise ValidationError({"payload": "فیلدهای لازم: " + ", ".join(missing)})
            if payload["discount_type"] not in {"percent", "fixed"} or int(payload["value"]) <= 0:
                raise ValidationError({"payload": "نوع یا مقدار تخفیف معتبر نیست."})
            if payload["discount_type"] == "percent" and int(payload["value"]) > 100:
                raise ValidationError({"value": "درصد تخفیف نمی‌تواند بیشتر از ۱۰۰ باشد."})
            if _date(payload["ends_at"], "ends_at") <= _date(payload["starts_at"], "starts_at"):
                raise ValidationError({"ends_at": "پایان باید بعد از شروع باشد."})
        elif not payload.get("discount_code_id"):
            raise ValidationError({"discount_code_id": "شناسه کد تخفیف پلتفرم لازم است."})
    return payload


@transaction.atomic
def submit_platform_change(*, actor, category, action, payload):
    if category not in PERMISSIONS:
        raise ValidationError({"category": "بخش تنظیمات معتبر نیست."})
    submit_permission, _ = PERMISSIONS[category]
    _require_permission(actor, submit_permission)
    payload = _validate_payload(category, action, payload)
    return PlatformChangeRequest.objects.create(
        category=category, action=action, payload=payload, requested_by=actor
    )


def _apply_commission(payload):
    scope = payload["scope"]
    seller = None
    category_key = payload.get("category_key", "") if scope == "category" else ""
    if scope == "seller":
        try:
            seller = SellerProfile.objects.get(pk=int(payload["seller_id"]))
        except (SellerProfile.DoesNotExist, TypeError, ValueError):
            raise ValidationError({"seller_id": "فروشگاه پیدا نشد."})
    effective_from = _date(payload["effective_from"], "effective_from")
    current = PlatformCommissionRule.objects.filter(
        scope=scope, category_key=category_key, seller=seller, is_active=True
    ).order_by("-version").first()
    if current and effective_from <= current.effective_from:
        raise ValidationError({"effective_from": "شروع نسخه جدید باید بعد از شروع نسخه فعلی باشد."})
    version = (current.version + 1) if current else 1
    if current:
        # Keep the old rule active until its scheduled end; historical orders
        # and orders before the new effective date continue using the old rate.
        current.effective_until = effective_from
        current.save(update_fields=["effective_until"])
    return PlatformCommissionRule.objects.create(
        scope=scope, category_key=category_key, seller=seller,
        rate_bps=int(payload["rate_bps"]), commission_basis=payload.get("commission_basis"), effective_from=effective_from,
        effective_until=_date(payload["effective_until"], "effective_until") if payload.get("effective_until") else None,
        version=version, is_active=True,
    )


def _apply_subscription(payload):
    code = str(payload["code"]).strip().lower()
    current = PlatformSubscriptionPlan.objects.filter(code=code).order_by("-version").first()
    version = current.version + 1 if current else 1
    effective_from = _date(payload["effective_from"], "effective_from")
    if current and effective_from <= current.effective_from:
        raise ValidationError({"effective_from": "شروع نسخه جدید باید بعد از شروع نسخه فعلی باشد."})
    if current and current.is_active:
        # The previous plan remains available until the new version starts.
        current.effective_until = effective_from
        current.save(update_fields=["effective_until"])
    return PlatformSubscriptionPlan.objects.create(
        code=code, title=str(payload["title"]).strip(),
        description=str(payload.get("description", "")),
        price_amount=int(payload["price_amount"]), duration_days=int(payload["duration_days"]),
        features=payload.get("features", {}), limits=payload.get("limits", {}),
        version=version, effective_from=effective_from, is_active=True,
    )


def _apply_platform_discount(action, payload):
    if action == "create":
        normalized_code = str(payload["code"]).strip().upper()
        if StoreDiscountCode.objects.filter(
            code=normalized_code, is_active=True, is_exhausted=False, deleted_at__isnull=True
        ).exists():
            raise ValidationError({"code": "این کد در حال حاضر رزرو شده است."})
        return StoreDiscountCode.objects.create(
            seller=None, issuer=StoreDiscountCode.Issuer.PLATFORM,
            code=normalized_code, discount_type=payload["discount_type"],
            value=int(payload["value"]),
            max_discount_amount=payload.get("max_discount_amount"),
            minimum_order_amount=int(payload.get("minimum_order_amount", 0)),
            starts_at=_date(payload["starts_at"], "starts_at"),
            ends_at=_date(payload["ends_at"], "ends_at"),
            usage_limit=payload.get("usage_limit"),
            per_user_limit=int(payload.get("per_user_limit", 1)),
            applies_to_all_products=bool(payload.get("applies_to_all_products", True)),
            is_active=True,
        )
    try:
        code = StoreDiscountCode.objects.select_for_update().get(
            pk=int(payload["discount_code_id"]), issuer=StoreDiscountCode.Issuer.PLATFORM, deleted_at__isnull=True
        )
    except (StoreDiscountCode.DoesNotExist, TypeError, ValueError):
        raise ValidationError({"discount_code_id": "کد تخفیف پلتفرم پیدا نشد."})
    if action == "cancel":
        code.is_active = False
        code.deleted_at = timezone.now()
        code.save(update_fields=["is_active", "deleted_at"])
        return code
    allowed = {
        "value", "max_discount_amount", "minimum_order_amount", "starts_at",
        "ends_at", "usage_limit", "per_user_limit", "applies_to_all_products",
    }
    updates = {key: value for key, value in payload.items() if key in allowed}
    if not updates:
        raise ValidationError({"payload": "هیچ فیلد قابل تغییری ارسال نشده است."})
    for key in ("starts_at", "ends_at"):
        if key in updates:
            updates[key] = _date(updates[key], key)
    if "value" in updates:
        updates["value"] = int(updates["value"])
    for key, value in updates.items():
        setattr(code, key, value)
    code.save(update_fields=list(updates))
    return code


@transaction.atomic
def decide_platform_change(*, actor, request_id, decision, note=""):
    try:
        change = PlatformChangeRequest.objects.select_for_update().get(pk=request_id)
    except PlatformChangeRequest.DoesNotExist:
        raise ValidationError("درخواست پیدا نشد.")
    if change.status != PlatformChangeRequest.Status.PENDING:
        raise ValidationError("این درخواست قبلاً تعیین تکلیف شده است.")
    if actor.pk == change.requested_by_id:
        raise PermissionDenied("ثبت‌کننده درخواست نمی‌تواند آن را تأیید یا رد کند.")
    _, approve_permission = PERMISSIONS[change.category]
    _require_permission(actor, approve_permission)
    if decision not in {"approved", "rejected"}:
        raise ValidationError({"decision": "تصمیم معتبر نیست."})
    now = timezone.now()
    PlatformChangeDecision.objects.create(
        request=change, actor=actor, decision=decision, note=note
    )
    change.approved_by = actor
    change.reviewed_at = now
    if decision == "rejected":
        change.status = PlatformChangeRequest.Status.REJECTED
        change.rejection_reason = note
    else:
        if change.category == PlatformChangeRequest.Category.COMMISSION:
            _apply_commission(change.payload)
        elif change.category == PlatformChangeRequest.Category.SUBSCRIPTION:
            _apply_subscription(change.payload)
        else:
            _apply_platform_discount(change.action, change.payload)
        change.status = PlatformChangeRequest.Status.APPLIED
        change.applied_at = now
    change.save(update_fields=[
        "approved_by", "reviewed_at", "status", "rejection_reason", "applied_at"
    ])
    return change


@transaction.atomic
def cancel_platform_change(*, actor, request_id, note=""):
    try:
        change = PlatformChangeRequest.objects.select_for_update().get(pk=request_id)
    except PlatformChangeRequest.DoesNotExist:
        raise ValidationError("درخواست پیدا نشد.")
    if change.requested_by_id != actor.pk:
        raise PermissionDenied("فقط ثبت‌کننده می‌تواند درخواست در انتظار را لغو کند.")
    if change.status != PlatformChangeRequest.Status.PENDING:
        raise ValidationError("فقط درخواست در انتظار تأیید قابل لغو است.")
    change.status = PlatformChangeRequest.Status.CANCELLED
    change.reviewed_at = timezone.now()
    change.save(update_fields=["status", "reviewed_at"])
    PlatformChangeDecision.objects.create(
        request=change, actor=actor, decision="cancelled", note=note
    )
    return change
