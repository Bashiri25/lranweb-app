from django.db import transaction
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ideas.models import Idea
from .models import InvestmentProposal, EquityHolder, EquityChange
from .serializers import InvestmentProposalSerializer, EquityHolderSerializer, EquityChangeSerializer

class InvestmentProposalListCreateView(generics.ListCreateAPIView):
    serializer_class = InvestmentProposalSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return InvestmentProposal.objects.filter(proposer=self.request.user) | InvestmentProposal.objects.filter(idea__owner=self.request.user)
    def perform_create(self, serializer):
        idea = serializer.validated_data["idea"]
        if idea.owner_id == self.request.user.id:
            raise ValidationError("مالک ایده نمی‌تواند برای ایده خودش پیشنهاد سرمایه‌گذاری ثبت کند.")
        if idea.status != "published" or idea.visibility != "public" or not idea.seeking_investment:
            raise ValidationError("فقط ایده‌های منتشرشده و عمومی که سرمایه‌پذیری را فعال کرده‌اند، پیشنهاد می‌پذیرند.")
        serializer.save(proposer=self.request.user)

class InvestmentProposalDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = InvestmentProposalSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"
    def get_queryset(self):
        return InvestmentProposal.objects.filter(proposer=self.request.user) | InvestmentProposal.objects.filter(idea__owner=self.request.user)
    def perform_update(self, serializer):
        proposal = self.get_object()
        if proposal.idea.owner_id != self.request.user.id and proposal.proposer_id != self.request.user.id:
            raise PermissionDenied()
        if proposal.status not in [InvestmentProposal.Status.DRAFT, InvestmentProposal.Status.SUBMITTED]:
            raise ValidationError("این پیشنهاد دیگر قابل ویرایش نیست.")
        serializer.save()

class EquityHolderListView(generics.ListAPIView):
    serializer_class = EquityHolderSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return EquityHolder.objects.filter(idea__owner=self.request.user).select_related("holder")

class EquityChangeCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    @transaction.atomic
    def post(self, request):
        idea_id = request.data.get("idea")
        try: idea = Idea.objects.select_for_update().get(id=idea_id, owner=request.user)
        except (Idea.DoesNotExist, ValueError, TypeError): raise PermissionDenied("فقط مالک ایده می‌تواند جدول سهام را ثبت کند.")
        serializer = EquityChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        holder = serializer.validated_data["holder"]
        amount = serializer.validated_data["change_amount"]
        reason = serializer.validated_data["reason"]
        current = EquityHolder.objects.filter(idea=idea, holder=holder).order_by("-recorded_at").first()
        new_total = (current.shares if current else 0) + amount
        if new_total < 0: raise ValidationError("تعداد سهام نمی‌تواند منفی شود.")
        change = EquityChange.objects.create(idea=idea, actor=request.user, holder=holder, change_amount=amount, reason=reason)
        EquityHolder.objects.create(idea=idea, holder=holder, shares=new_total, recorded_by=request.user, note=reason)
        return Response(EquityChangeSerializer(change).data, status=201)
