from rest_framework import serializers
from .models import InvestmentProposal, EquityHolder, EquityChange

class InvestmentProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvestmentProposal
        fields = ["public_id", "idea", "proposer", "amount", "currency", "equity_percent", "terms", "status", "created_at"]
        read_only_fields = ["public_id", "proposer", "status", "created_at"]

class EquityHolderSerializer(serializers.ModelSerializer):
    holder_name = serializers.SerializerMethodField()
    class Meta:
        model = EquityHolder
        fields = ["id", "idea", "holder", "holder_name", "shares", "share_class", "recorded_by", "recorded_at", "note"]
        read_only_fields = ["id", "holder_name", "recorded_by", "recorded_at"]
    def get_holder_name(self, obj):
        return obj.holder.display_name or obj.holder.username

class EquityChangeSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquityChange
        fields = ["public_id", "idea", "actor", "holder", "change_amount", "reason", "created_at"]
        read_only_fields = ["public_id", "actor", "created_at"]
