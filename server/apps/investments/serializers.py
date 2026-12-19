from rest_framework import serializers
from .models import InvestmentProposal, EquityHolder, EquityChange

class InvestmentProposalSerializer(serializers.ModelSerializer):
    amount = serializers.IntegerField(min_value=1)
    equity_percent = serializers.DecimalField(max_digits=7, decimal_places=4, min_value=0, max_value=100, required=False, allow_null=True)
    class Meta:
        model = InvestmentProposal
        fields = ["public_id", "idea", "proposer", "amount", "currency", "equity_percent", "terms", "status", "created_at"]
        read_only_fields = ["public_id", "proposer", "status", "created_at"]
