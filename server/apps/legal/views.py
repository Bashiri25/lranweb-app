from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import NotFound, ValidationError, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import AgreementTemplate, Agreement, AgreementParty
from .serializers import AgreementTemplateSerializer, AgreementSerializer, AgreementPartySerializer

User = get_user_model()

class AgreementTemplateListView(generics.ListAPIView):
    queryset = AgreementTemplate.objects.filter(is_active=True)
    serializer_class = AgreementTemplateSerializer
    permission_classes = [permissions.IsAuthenticated]

class AgreementListCreateView(generics.ListCreateAPIView):
    serializer_class = AgreementSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Agreement.objects.filter(parties__user=self.request.user).distinct() | Agreement.objects.filter(created_by=self.request.user)
    @transaction.atomic
    def perform_create(self, serializer):
        template = serializer.validated_data["template"]
        ids = self.request.data.get("party_ids", [])
        if not isinstance(ids, list) or not ids or len(ids) > 20:
            raise ValidationError({"party_ids": "طرف‌های توافق را مشخص کن."})
        users = list(User.objects.filter(public_id__in=ids))
        if len(users) != len(set(ids)) or self.request.user in users:
            raise ValidationError({"party_ids": "شناسه طرف‌ها نامعتبر یا تکراری است."})
        agreement = serializer.save(created_by=self.request.user, body_snapshot=template.body, status=Agreement.Status.PENDING)
        AgreementParty.objects.create(agreement=agreement, user=self.request.user, accepted_at=timezone.now(), signature_method="platform_ack")
        AgreementParty.objects.bulk_create([AgreementParty(agreement=agreement, user=user) for user in users])
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return response

class AgreementRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        try:
            party = AgreementParty.objects.select_for_update().select_related("agreement").get(
                agreement__public_id=public_id,
                user=request.user,
            )
        except AgreementParty.DoesNotExist:
            raise NotFound("توافق پیدا نشد.")

        agreement = Agreement.objects.select_for_update().get(pk=party.agreement_id)
        if party.accepted_at or party.declined_at:
            raise ValidationError("پاسخ این کاربر قبلاً ثبت شده است.")
        if agreement.status != Agreement.Status.PENDING:
            raise ValidationError("این توافق دیگر در انتظار پاسخ نیست.")
        if agreement.expires_at and agreement.expires_at <= timezone.now():
            agreement.status = Agreement.Status.EXPIRED
            agreement.save(update_fields=["status"])
            return Response({"detail": "مهلت توافق به پایان رسیده است."}, status=400)

        decision = request.data.get("decision")
        now = timezone.now()
        if decision == "accept":
            party.accepted_at = now
            party.signature_method = "platform_ack"
        elif decision == "decline":
            party.declined_at = now
        else:
            raise ValidationError({"decision": "مقدار accept یا decline مجاز است."})

        party.save(update_fields=["accepted_at", "declined_at", "signature_method"])
        if decision == "decline":
            agreement.status = Agreement.Status.DECLINED
        elif not agreement.parties.filter(
            accepted_at__isnull=True,
            declined_at__isnull=True,
        ).exists():
            agreement.status = Agreement.Status.ACCEPTED
        agreement.save(update_fields=["status"])
        return Response(AgreementPartySerializer(party).data)
