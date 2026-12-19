from rest_framework import serializers
from .models import AgreementTemplate, Agreement, AgreementParty

class AgreementTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgreementTemplate
        fields = ["id", "title", "agreement_type", "version", "body"]
        read_only_fields = fields

class AgreementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Agreement
        fields = ["public_id", "title", "template", "body_snapshot", "status", "expires_at", "created_at"]
        read_only_fields = ["public_id", "body_snapshot", "status", "created_at"]

class AgreementPartySerializer(serializers.ModelSerializer):
    class Meta:
        model = AgreementParty
        fields = ["user", "accepted_at", "declined_at", "signature_method", "signature_reference"]
        read_only_fields = fields
