from django.utils import timezone
from rest_framework import serializers
from .models import CommissionRule, CommissionCharge, SubscriptionPlan, DiscountCode, PlatformManagerAccount, ManagerDecision, ManagerDecisionVote, ManagerEquityTransferRequest, ManagerEquityOpeningProposal, EquityHolder, EquityLedgerEntry, FinancialAccount, FinancialTransaction, FinancialLedgerEntry


class PlatformManagerAccountSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    display_name = serializers.CharField(source="user.display_name", read_only=True)
    class Meta:
        model = PlatformManagerAccount
        fields = ["slot", "username", "display_name", "is_active", "voting_weight", "created_at"]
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
            "billing_period_days", "features", "effective_at", "is_active", "created_by_name", "created_at",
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


class ManagerDecisionVoteSerializer(serializers.ModelSerializer):
    manager_slot = serializers.CharField(source="manager.get_slot_display", read_only=True)

    class Meta:
        model = ManagerDecisionVote
        fields = ["manager_slot", "choice", "weight_snapshot", "comment", "cast_at"]
        read_only_fields = ["manager_slot", "weight_snapshot", "cast_at"]


class ManagerDecisionSerializer(serializers.ModelSerializer):
    created_by_slot = serializers.CharField(source="created_by.get_slot_display", read_only=True)
    votes = ManagerDecisionVoteSerializer(many=True, read_only=True)
    yes_weight = serializers.SerializerMethodField()
    no_weight = serializers.SerializerMethodField()
    abstain_weight = serializers.SerializerMethodField()

    class Meta:
        model = ManagerDecision
        fields = [
            "public_id", "title", "description", "scope", "approval_mode",
            "quorum_percent", "pass_percent", "created_by_slot", "status",
            "opens_at", "closes_at", "finalized_at", "result_summary",
            "yes_weight", "no_weight", "abstain_weight", "votes", "created_at",
        ]
        read_only_fields = [
            "public_id", "created_by_slot", "status", "finalized_at",
            "result_summary", "yes_weight", "no_weight", "abstain_weight",
            "votes", "created_at",
        ]

    def validate(self, attrs):
        opens = attrs.get("opens_at", timezone.now())
        closes = attrs.get("closes_at")
        if closes and closes <= opens:
            raise serializers.ValidationError({"closes_at": "مهلت رأی‌گیری باید بعد از زمان شروع باشد."})
        for field in ("quorum_percent", "pass_percent"):
            value = attrs.get(field, 50)
            if value < 0 or value > 100:
                raise serializers.ValidationError({field: "مقدار باید بین صفر تا ۱۰۰ باشد."})
        return attrs

    def _weight(self, obj, choice):
        return sum((v.weight_snapshot for v in obj.votes.filter(choice=choice)), start=0)

    def get_yes_weight(self, obj):
        return str(self._weight(obj, ManagerDecisionVote.Choice.YES))

    def get_no_weight(self, obj):
        return str(self._weight(obj, ManagerDecisionVote.Choice.NO))

    def get_abstain_weight(self, obj):
        return str(self._weight(obj, ManagerDecisionVote.Choice.ABSTAIN))


class ManagerEquityTransferRequestSerializer(serializers.ModelSerializer):
    recipient_identifier = serializers.CharField(required=False, allow_blank=True, max_length=180)
    recipient_name = serializers.CharField(required=False, allow_blank=True, max_length=180)
    recipient_manager = serializers.PrimaryKeyRelatedField(
        queryset=PlatformManagerAccount.objects.filter(is_active=True), required=False,
        allow_null=True, write_only=True,
    )
    recipient_manager_slot = serializers.CharField(source="recipient_manager.get_slot_display", read_only=True, allow_null=True)
    from_manager_slot = serializers.CharField(source="from_manager.get_slot_display", read_only=True)
    reviewed_by_slot = serializers.CharField(source="reviewed_by.get_slot_display", read_only=True)

    class Meta:
        model = ManagerEquityTransferRequest
        fields = [
            "public_id", "from_manager_slot", "recipient_name", "recipient_identifier",
            "recipient_manager", "recipient_manager_slot", "transfer_kind", "consideration_amount", "consideration_currency",
            "equity_percent", "reason", "status", "reviewed_by_slot",
            "review_note", "created_at", "reviewed_at",
        ]
        read_only_fields = ["public_id", "from_manager_slot", "recipient_manager_slot", "status", "reviewed_by_slot", "review_note", "created_at", "reviewed_at"]

    def validate_equity_percent(self, value):
        if value <= 0 or value > 100:
            raise serializers.ValidationError("درصد سهام باید بیشتر از صفر و حداکثر ۱۰۰ باشد.")
        return value

    def validate_recipient_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("نام دریافت‌کننده الزامی است.")
        return value

    def validate_recipient_identifier(self, value):
        return value.strip()

    def validate(self, attrs):
        recipient_identifier = attrs.get("recipient_identifier", "")
        recipient_manager = attrs.get("recipient_manager")
        if bool(recipient_identifier) == bool(recipient_manager):
            raise serializers.ValidationError("برای دریافت‌کننده، یا شناسه سهام‌دار را وارد کنید یا حساب مدیر مقصد را انتخاب کنید.")
        if not recipient_manager and not attrs.get("recipient_name", "").strip():
            raise serializers.ValidationError({"recipient_name": "نام دریافت‌کننده سهام‌دار الزامی است."})
        if recipient_manager and recipient_manager.is_active is False:
            raise serializers.ValidationError({"recipient_manager": "حساب مدیر مقصد فعال نیست."})
        amount = attrs.get("consideration_amount")
        if amount is not None and amount < 0:
            raise serializers.ValidationError({"consideration_amount": "ارزش معامله نمی‌تواند منفی باشد."})
        if attrs.get("transfer_kind") == "sale" and (amount is None or amount <= 0):
            raise serializers.ValidationError({"consideration_amount": "برای فروش سهام، مبلغ معامله باید مشخص و بیشتر از صفر باشد."})
        attrs["consideration_currency"] = attrs.get("consideration_currency", "IRR").upper()
        return attrs


class EquityHolderSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquityHolder
        fields = ["public_id", "name", "identifier", "equity_percent", "created_at", "updated_at"]
        read_only_fields = fields


class EquityLedgerEntrySerializer(serializers.ModelSerializer):
    holder_name = serializers.CharField(source="holder.name", read_only=True, allow_null=True)
    manager_slot = serializers.CharField(source="manager.get_slot_display", read_only=True, allow_null=True)
    source_manager_slot = serializers.CharField(source="source_manager.get_slot_display", read_only=True, allow_null=True)

    class Meta:
        model = EquityLedgerEntry
        fields = [
            "public_id", "holder_name", "manager_slot", "entry_type", "amount_percent",
            "balance_before", "balance_after", "source_manager_slot",
            "source_balance_before", "source_balance_after", "created_at",
        ]
        read_only_fields = fields


class FinancialAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinancialAccount
        fields = ["public_id", "code", "title", "currency", "balance", "is_active", "created_at", "updated_at"]
        read_only_fields = ["public_id", "balance", "created_at", "updated_at"]

    def validate_currency(self, value):
        value = value.strip().upper()
        if len(value) != 3 or not value.isalpha():
            raise serializers.ValidationError("کد ارز باید سه حرف لاتین باشد.")
        return value


class FinancialTransactionSerializer(serializers.ModelSerializer):
    account_title = serializers.CharField(source="account.title", read_only=True)
    currency = serializers.CharField(source="account.currency", read_only=True)
    initiated_by_slot = serializers.CharField(source="initiated_by.get_slot_display", read_only=True)
    reviewed_by_slot = serializers.CharField(source="reviewed_by.get_slot_display", read_only=True)

    class Meta:
        model = FinancialTransaction
        fields = [
            "public_id", "account", "account_title", "currency", "direction", "purpose",
            "amount", "description", "external_reference", "initiated_by_slot",
            "reviewed_by_slot", "status", "review_note", "created_at", "reviewed_at",
        ]
        read_only_fields = [
            "public_id", "account_title", "currency", "initiated_by_slot",
            "reviewed_by_slot", "status", "review_note", "created_at", "reviewed_at",
        ]

    def validate(self, attrs):
        account = attrs.get("account", getattr(self.instance, "account", None))
        if account and not account.is_active:
            raise serializers.ValidationError({"account": "این حساب مالی غیرفعال است."})
        if attrs.get("amount", 0) <= 0:
            raise serializers.ValidationError({"amount": "مبلغ باید بیشتر از صفر باشد."})
        description = attrs.get("description", "")
        if not description.strip():
            raise serializers.ValidationError({"description": "شرح تراکنش الزامی است."})
        reference = attrs.get("external_reference", "").strip()
        if not reference:
            raise serializers.ValidationError({"external_reference": "شماره پیگیری بانکی یا شناسه سند مالی الزامی است."})
        if len(reference) > 160:
            raise serializers.ValidationError({"external_reference": "شناسه مرجع بیش از حد مجاز است."})
        if account and FinancialTransaction.objects.filter(account=account, external_reference=reference).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError({"external_reference": "این شناسه مرجع قبلاً برای همین حساب ثبت شده است."})
        attrs["external_reference"] = reference
        return attrs


class FinancialLedgerEntrySerializer(serializers.ModelSerializer):
    account_code = serializers.CharField(source="account.code", read_only=True)
    account_title = serializers.CharField(source="account.title", read_only=True)
    currency = serializers.CharField(source="account.currency", read_only=True)
    transaction_reference = serializers.CharField(source="transaction.public_id", read_only=True)

    class Meta:
        model = FinancialLedgerEntry
        fields = [
            "public_id", "transaction_reference", "account_code", "account_title",
            "currency", "direction", "amount", "balance_before", "balance_after",
            "created_at",
        ]
        read_only_fields = fields


class ManagerEquityOpeningProposalSerializer(serializers.ModelSerializer):
    proposed_by_slot = serializers.CharField(source="proposed_by.get_slot_display", read_only=True)
    reviewed_by_slot = serializers.CharField(source="reviewed_by.get_slot_display", read_only=True)

    class Meta:
        model = ManagerEquityOpeningProposal
        fields = [
            "public_id", "proposed_by_slot", "manager_one_percent",
            "manager_two_percent", "reason", "status", "reviewed_by_slot",
            "review_note", "created_at", "reviewed_at",
        ]
        read_only_fields = [
            "public_id", "proposed_by_slot", "status", "reviewed_by_slot",
            "review_note", "created_at", "reviewed_at",
        ]

    def validate(self, attrs):
        first = attrs.get("manager_one_percent", getattr(self.instance, "manager_one_percent", None))
        second = attrs.get("manager_two_percent", getattr(self.instance, "manager_two_percent", None))
        if first is None or second is None or first < 0 or second < 0 or first > 100 or second > 100:
            raise serializers.ValidationError("درصد سهام هر مدیر باید بین صفر تا ۱۰۰ باشد.")
        if first + second != 100:
            raise serializers.ValidationError("مجموع سهام اولیه دو مدیر باید دقیقاً ۱۰۰ درصد باشد.")
        return attrs


class ManagerCommissionPayoutRequestSerializer(serializers.ModelSerializer):
    manager_slot = serializers.CharField(source="manager.get_slot_display", read_only=True)
    destination_iban = serializers.CharField(write_only=True, max_length=34)
    destination_iban_last4 = serializers.SerializerMethodField()

    class Meta:
        from .models import ManagerCommissionPayoutRequest
        model = ManagerCommissionPayoutRequest
        fields = [
            "public_id", "manager_slot", "amount", "currency", "beneficiary_name",
            "destination_iban", "destination_iban_last4", "status", "provider_reference",
            "failure_reason", "created_at", "processed_at",
        ]
        read_only_fields = ["public_id", "manager_slot", "status", "provider_reference",
                            "failure_reason", "created_at", "processed_at", "destination_iban_last4"]

    def get_destination_iban_last4(self, obj):
        return obj.destination_iban[-4:]

    def validate_currency(self, value):
        value = value.strip().upper()
        if len(value) != 3 or not value.isalpha():
            raise serializers.ValidationError("کد ارز باید سه حرف باشد.")
        return value

    def validate_destination_iban(self, value):
        import re
        value = re.sub(r"\s+", "", value).upper()
        if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}", value):
            raise serializers.ValidationError("شماره شبا/IBAN معتبر نیست.")
        return value

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("مبلغ برداشت باید بیشتر از صفر باشد.")
        return value


class EmployeeSalaryExpenseSerializer(serializers.ModelSerializer):
    proposed_by_slot = serializers.CharField(source="proposed_by.get_slot_display", read_only=True)
    reviewed_by_slot = serializers.CharField(source="reviewed_by.get_slot_display", read_only=True)

    class Meta:
        from .models import EmployeeSalaryExpense
        model = EmployeeSalaryExpense
        fields = [
            "public_id", "employee_name", "employee_reference", "amount", "currency",
            "salary_period_start", "salary_period_end", "payment_reference", "note",
            "status", "proposed_by_slot", "reviewed_by_slot", "review_note",
            "created_at", "reviewed_at",
        ]
        read_only_fields = ["public_id", "status", "proposed_by_slot", "reviewed_by_slot",
                            "review_note", "created_at", "reviewed_at"]

    def validate_currency(self, value):
        value = value.strip().upper()
        if len(value) != 3 or not value.isalpha():
            raise serializers.ValidationError("کد ارز باید سه حرف باشد.")
        return value

    def validate(self, attrs):
        if attrs.get("amount", 0) <= 0:
            raise serializers.ValidationError({"amount": "مبلغ حقوق باید بیشتر از صفر باشد."})
        if attrs.get("salary_period_end") < attrs.get("salary_period_start"):
            raise serializers.ValidationError("پایان دوره حقوق نمی‌تواند قبل از شروع آن باشد.")
        return attrs
