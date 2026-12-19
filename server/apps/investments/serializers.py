from rest_framework import serializers
from .models import InvestmentProposal, InvestmentCampaign, EquityHolder, EquityChange


class InvestmentProposalSerializer(serializers.ModelSerializer):
    amount = serializers.IntegerField(min_value=1)
    equity_percent = serializers.DecimalField(max_digits=7, decimal_places=4, min_value=0, max_value=100, required=False, allow_null=True)

    class Meta:
        model = InvestmentProposal
        fields = ["public_id", "idea", "proposer", "amount", "currency", "equity_percent", "terms", "status", "created_at"]
        read_only_fields = ["public_id", "proposer", "status", "created_at"]

    def validate_currency(self, value):
        if value != "IRR":
            raise serializers.ValidationError("در نسخه فعلی، مبالغ سرمایه‌گذاری فقط باید به ریال ایران باشند.")
        return value


class EquityHolderSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquityHolder
        fields = ["id", "idea", "holder", "shares", "share_class", "recorded_by", "recorded_at", "note"]
        read_only_fields = ["id", "recorded_by", "recorded_at"]


class EquityChangeSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquityChange
        fields = ["public_id", "idea", "actor", "holder", "change_amount", "reason", "created_at"]
        read_only_fields = ["public_id", "actor", "created_at"]


class InvestmentCampaignSerializer(serializers.ModelSerializer):
    idea = serializers.PrimaryKeyRelatedField(read_only=True)
    total_committed = serializers.SerializerMethodField()
    remaining_amount = serializers.SerializerMethodField()
    progress_percent = serializers.SerializerMethodField()

    class Meta:
        model = InvestmentCampaign
        fields = ["idea", "target_amount", "minimum_contribution", "maximum_contribution",
                  "is_active", "total_committed", "remaining_amount", "progress_percent",
                  "created_at", "updated_at"]
        read_only_fields = ["idea", "total_committed", "remaining_amount", "progress_percent",
                            "created_at", "updated_at"]

    def validate(self, attrs):
        target = attrs.get("target_amount", getattr(self.instance, "target_amount", None))
        minimum = attrs.get("minimum_contribution", getattr(self.instance, "minimum_contribution", 1))
        maximum = attrs.get("maximum_contribution", getattr(self.instance, "maximum_contribution", None))
        if target is None or target < 1:
            raise serializers.ValidationError({"target_amount": "هدف مالی باید بیشتر از صفر باشد."})
        if minimum < 1:
            raise serializers.ValidationError({"minimum_contribution": "حداقل مشارکت باید بیشتر از صفر باشد."})
        if maximum is not None and maximum < minimum:
            raise serializers.ValidationError({"maximum_contribution": "حداکثر مشارکت نباید کمتر از حداقل باشد."})
        return attrs

    def get_total_committed(self, obj):
        from django.db.models import Sum
        value = InvestmentProposal.objects.filter(
            idea=obj.idea, currency="IRR",
            status__in=[InvestmentProposal.Status.SUBMITTED, InvestmentProposal.Status.UNDER_REVIEW,
                        InvestmentProposal.Status.ACCEPTED]
        ).aggregate(total=Sum("amount"))["total"]
        return value or 0

    def get_remaining_amount(self, obj):
        return max(0, obj.target_amount - self.get_total_committed(obj))

    def get_progress_percent(self, obj):
        return min(100, round(self.get_total_committed(obj) * 100 / obj.target_amount, 2))


class InvestmentProposalEventSerializer(serializers.ModelSerializer):
    actor_display = serializers.CharField(source="actor.display_name", read_only=True)

    class Meta:
        from .models import InvestmentProposalEvent
        model = InvestmentProposalEvent
        fields = ["from_status", "to_status", "note", "actor_display", "created_at"]


class EquityTransferSerializer(serializers.ModelSerializer):
    class Meta:
        from .models import EquityTransfer
        model = EquityTransfer
        fields = ["public_id", "idea", "from_holder", "to_holder", "shares", "note",
                  "recipient_approved", "owner_approved", "status", "created_at", "updated_at"]
        read_only_fields = ["public_id", "from_holder", "recipient_approved", "owner_approved",
                            "status", "created_at", "updated_at"]
