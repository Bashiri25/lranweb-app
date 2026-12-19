from django.utils import timezone
from rest_framework import serializers
from .models import CommissionRule, CommissionCharge, SubscriptionPlan, DiscountCode, PlatformManagerAccount


class PlatformManagerAccountSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    display_name = serializers.CharField(source="user.display_name", read_only=True)
    class Meta:
        model = PlatformManagerAccount
        fields = ["slot", "username", "display_name", "is_active", "created_at"]
        read_only_fields = fields


class CommissionRuleSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.display_name", read_only=True)
    class Meta:
        model = CommissionRule
        fields = ["public_id", "scope", "category", "rate_percent", "effective_at", "created_by_name", "created_at"]
        read_only_fields = ["public_id", "created_by_name", "created_at"]

    def validate_rate_percent(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError("درصد پورسانت باید بین صفر تا ۱۰۰ باشد.")
        return value

    def validate(self, attrs):
        attrs["category"] = attrs.get("category", "default").strip().lower() or "default"
        return attrs


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.display_name", read_only=True)
    class Meta:
        model = SubscriptionPlan
        fields = [
            "public_id", "code", "title", "description", "amount", "currency",
            "billing_period_days", "features", "voting_enabled", "voting_weight",
            "voting_scopes", "votes_per_period", "vote_period_days",
            "effective_at", "is_active", "created_by_name", "created_at",
        ]
        read_only_fields = ["public_id", "created_by_name", "created_at"]

    def validate(self, attrs):
        if attrs.get("billing_period_days", 30) < 1:
            raise serializers.ValidationError({"billing_period_days": "مدت اشتراک باید حداقل یک روز باشد."})
        features = attrs.get("features", {})
        if not isinstance(features, dict):
            raise serializers.ValidationError({"features": "امکانات اشتراک باید یک شیء تنظیمات باشد."})
        if len(features) > 100:
            raise serializers.ValidationError({"features": "حداکثر ۱۰۰ قابلیت یا محدودیت قابل تعریف است."})
        for key, value in features.items():
            if not isinstance(key, str) or not key.strip() or len(key) > 80:
                raise serializers.ValidationError({"features": "نام هر قابلیت باید متنی و حداکثر ۸۰ نویسه باشد."})
            if not isinstance(value, (bool, int, float, str, list, dict, type(None))):
                raise serializers.ValidationError({"features": f"مقدار قابلیت «{key}» معتبر نیست."})
        weight = attrs.get("voting_weight", 1)
        if weight < 0 or weight > 1000:
            raise serializers.ValidationError({"voting_weight": "وزن رأی باید بین صفر تا ۱۰۰۰ باشد."})
        scopes = attrs.get("voting_scopes", [])
        allowed_scopes = {"platform", "ideas", "investments", "communities", "teams", "polls"}
        if (
            not isinstance(scopes, list)
            or any(not isinstance(scope, str) or scope not in allowed_scopes for scope in scopes)
            or len(scopes) != len(set(scopes))
        ):
            raise serializers.ValidationError({"voting_scopes": "حوزه‌های رأی‌گیری انتخاب‌شده معتبر نیستند."})
        if attrs.get("vote_period_days", 30) < 1:
            raise serializers.ValidationError({"vote_period_days": "دوره محدودیت رأی باید حداقل یک روز باشد."})
        attrs["code"] = attrs.get("code", "").strip().lower()
        attrs["currency"] = attrs.get("currency", "IRR").upper()
        return attrs


class DiscountCodeSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.display_name", read_only=True)
    redemption_count = serializers.SerializerMethodField()
    class Meta:
        model = DiscountCode
        fields = ["public_id", "code", "title", "scope", "discount_type", "value", "currency", "min_order_amount", "starts_at", "expires_at", "max_redemptions", "max_per_user", "is_active", "redemption_count", "created_by_name", "created_at", "updated_at"]
        read_only_fields = ["public_id", "redemption_count", "created_by_name", "created_at", "updated_at"]

    def get_redemption_count(self, obj):
        from .models import DiscountRedemption
        return obj.redemptions.exclude(status=DiscountRedemption.Status.RELEASED).count()

    def validate_code(self, value):
        value = value.strip().upper()
        if not value or not value.replace("-", "").replace("_", "").isalnum():
            raise serializers.ValidationError("کد تخفیف فقط می‌تواند شامل حروف، عدد، خط تیره و زیرخط باشد.")
        return value

    def validate(self, attrs):
        discount_type = attrs.get("discount_type", getattr(self.instance, "discount_type", None))
        value = attrs.get("value", getattr(self.instance, "value", None))
        if value is not None and value <= 0:
            raise serializers.ValidationError({"value": "مقدار تخفیف باید بیشتر از صفر باشد."})
        if discount_type == DiscountCode.DiscountType.FIXED and value is not None and value != value.to_integral_value():
            raise serializers.ValidationError({"value": "تخفیف مبلغ ثابت باید عدد صحیح باشد."})
        if discount_type == DiscountCode.DiscountType.PERCENT and value is not None and value > 100:
            raise serializers.ValidationError({"value": "تخفیف درصدی نمی‌تواند بیشتر از ۱۰۰ باشد."})
        starts = attrs.get("starts_at", getattr(self.instance, "starts_at", None))
        expires = attrs.get("expires_at", getattr(self.instance, "expires_at", None))
        if starts and expires and expires <= starts:
            raise serializers.ValidationError({"expires_at": "تاریخ پایان باید بعد از تاریخ شروع باشد."})
        if attrs.get("max_per_user", getattr(self.instance, "max_per_user", 1)) < 1:
            raise serializers.ValidationError({"max_per_user": "محدودیت هر کاربر باید حداقل یک باشد."})
        if attrs.get("currency", getattr(self.instance, "currency", "IRR")):
            attrs["currency"] = attrs.get("currency", getattr(self.instance, "currency", "IRR")).upper()
        if self.instance and "code" in attrs and attrs["code"] != self.instance.code:
            raise serializers.ValidationError({"code": "کد تخفیف پس از ایجاد قابل تغییر نیست."})
        return attrs



class CommissionChargeSerializer(serializers.ModelSerializer):
    scope_label = serializers.CharField(source="get_scope_display", read_only=True)

    class Meta:
        model = CommissionCharge
        fields = [
            "public_id", "scope", "scope_label", "category", "target_type",
            "target_reference", "currency", "base_amount", "rate_percent",
            "commission_amount", "assessed_at", "created_at",
        ]
        read_only_fields = fields
