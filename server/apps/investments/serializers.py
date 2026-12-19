from rest_framework import serializers
from .models import InvestmentProposal, EquityHolder, EquityChange

class InvestmentProposalSerializer(serializers.ModelSerializer):
    amount = serializers.IntegerField(min_value=1)
    equity_percent = serializers.DecimalField(max_digits=7, decimal_places=4, min_value=0, max_value=100, required=False, allow_null=True)
    class Meta:
        model = InvestmentProposal
        fields = ["public_id", "idea", "proposer", "amount", "currency", "equity_percent", "terms", "status", "created_at"]
        read_only_fields = ["public_id", "proposer", "status", "created_at"]


class InvestmentCampaignSerializer(serializers.ModelSerializer):
    idea = serializers.PrimaryKeyRelatedField(read_only=True)
    total_committed = serializers.SerializerMethodField()
    remaining_amount = serializers.SerializerMethodField()
    progress_percent = serializers.SerializerMethodField()

    class Meta:
        from .models import InvestmentCampaign
        model = InvestmentCampaign
        fields = ["idea", "target_amount", "minimum_contribution", "maximum_contribution",
                  "is_active", "total_committed", "remaining_amount", "progress_percent",
                  "created_at", "updated_at"]
        read_only_fields = ["idea", "total_committed", "remaining_amount", "progress_percent",
                            "created_at", "updated_at"]

    def get_total_committed(self, obj):
        from .models import InvestmentProposal
        from django.db.models import Sum
        value = InvestmentProposal.objects.filter(
            idea=obj.idea,
            status__in=[InvestmentProposal.Status.SUBMITTED, InvestmentProposal.Status.UNDER_REVIEW,
                        InvestmentProposal.Status.ACCEPTED]
        ).aggregate(total=Sum("amount"))["total"]
        return value or 0

    def get_remaining_amount(self, obj):
        return max(0, obj.target_amount - self.get_total_committed(obj))

    def get_progress_percent(self, obj):
        return min(100, round(self.get_total_committed(obj) * 100 / obj.target_amount, 2))
