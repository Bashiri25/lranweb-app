from django.db import transaction
from django.db.models import OuterRef, Subquery
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.ideas.models import Idea
from .models import InvestmentProposal, InvestmentCampaign, InvestmentProposalEvent, EquityHolder, EquityChange
from .serializers import InvestmentProposalSerializer, InvestmentCampaignSerializer, InvestmentProposalEventSerializer, EquityHolderSerializer, EquityChangeSerializer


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
        # فقط سرمایه‌گذارِ ثبت‌کننده می‌تواند پیش‌نویس خودش را ویرایش کند.
        if proposal.proposer_id != self.request.user.id:
            raise PermissionDenied("فقط ثبت‌کننده پیشنهاد می‌تواند آن را ویرایش کند.")
        if proposal.status != InvestmentProposal.Status.DRAFT:
            raise ValidationError("بعد از ارسال پیشنهاد، ویرایش آن بسته می‌شود.")
        target_idea = serializer.validated_data.get("idea", proposal.idea)
        if target_idea.owner_id == self.request.user.id:
            raise ValidationError({"idea": "نمی‌توانی برای ایده خودت پیشنهاد سرمایه‌گذاری ثبت کنی."})
        if (
            target_idea.status != "published"
            or target_idea.visibility != "public"
            or not target_idea.seeking_investment
        ):
            raise ValidationError({"idea": "پیشنهاد فقط به ایده عمومی و فعال در جذب سرمایه متصل می‌شود."})
        serializer.save()


class EquityHolderListView(generics.ListAPIView):
    serializer_class = EquityHolderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        latest_record = EquityHolder.objects.filter(
            idea_id=OuterRef("idea_id"), holder_id=OuterRef("holder_id")
        ).order_by("-recorded_at", "-pk").values("pk")[:1]
        return EquityHolder.objects.filter(
            idea__owner=self.request.user, pk=Subquery(latest_record)
        ).select_related("idea", "holder", "recorded_by")


class EquityChangeCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        idea_id = request.data.get("idea")
        try:
            idea = Idea.objects.select_for_update().get(id=idea_id, owner=request.user)
        except (Idea.DoesNotExist, ValueError, TypeError):
            raise PermissionDenied("فقط مالک ایده می‌تواند جدول سهام را ثبت کند.")
        serializer = EquityChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        holder = serializer.validated_data["holder"]
        amount = serializer.validated_data["change_amount"]
        reason = serializer.validated_data["reason"]
        current = EquityHolder.objects.filter(idea=idea, holder=holder).order_by("-recorded_at", "-pk").first()
        new_total = (current.shares if current else 0) + amount
        if new_total < 0:
            raise ValidationError("تعداد سهام نمی‌تواند منفی شود.")
        change = EquityChange.objects.create(idea=idea, actor=request.user, holder=holder,
                                             change_amount=amount, reason=reason)
        EquityHolder.objects.create(idea=idea, holder=holder, shares=new_total,
                                    recorded_by=request.user, note=reason)
        return Response(EquityChangeSerializer(change).data, status=201)


class InvestmentCampaignView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, public_id):
        from rest_framework.exceptions import NotFound
        campaign = InvestmentCampaign.objects.filter(idea__public_id=public_id).first()
        if not campaign:
            raise NotFound("کمپین سرمایه‌گذاری پیدا نشد.")
        if not (campaign.idea.status == "published" and campaign.idea.visibility == "public"):
            if campaign.idea.owner_id != self.request.user.id:
                raise NotFound("کمپین سرمایه‌گذاری پیدا نشد.")
        return campaign

    def get(self, request, public_id):
        campaign = self.get_object(public_id)
        return Response(InvestmentCampaignSerializer(campaign).data)

    @transaction.atomic
    def put(self, request, public_id):
        idea = Idea.objects.select_for_update().filter(public_id=public_id, owner=request.user).first()
        if not idea:
            raise PermissionDenied("فقط مالک ایده می‌تواند کمپین را تنظیم کند.")
        if not idea.seeking_investment:
            raise ValidationError("ابتدا پذیرش سرمایه‌گذاری را برای ایده فعال کنید.")
        campaign = InvestmentCampaign.objects.select_for_update().filter(idea=idea).first()
        created = campaign is None
        serializer = InvestmentCampaignSerializer(campaign, data=request.data, partial=True) if campaign else InvestmentCampaignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        target = values.get("target_amount", campaign.target_amount if campaign else None)
        minimum = values.get("minimum_contribution", campaign.minimum_contribution if campaign else 1)
        maximum = values.get("maximum_contribution", campaign.maximum_contribution if campaign else None)
        if target is None or target < 1 or minimum < 1 or (maximum is not None and maximum < minimum):
            raise ValidationError("مقادیر هدف و بازه مشارکت معتبر نیستند.")
        from django.db.models import Sum
        committed = InvestmentProposal.objects.filter(
            idea=idea,
            currency="IRR",
            status__in=[
                InvestmentProposal.Status.SUBMITTED,
                InvestmentProposal.Status.UNDER_REVIEW,
                InvestmentProposal.Status.ACCEPTED,
            ],
        ).aggregate(total=Sum("amount"))["total"] or 0
        if target < committed:
            raise ValidationError({"target_amount": "هدف کمپین نمی‌تواند از مبلغ تعهدشده کمتر باشد."})
        if campaign:
            serializer.save()
        else:
            campaign = InvestmentCampaign.objects.create(idea=idea, **values)
            serializer = InvestmentCampaignSerializer(campaign)
        return Response(serializer.data, status=201 if created else 200)


class InvestmentProposalSubmitView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        proposal = InvestmentProposal.objects.select_for_update().filter(
            public_id=public_id, proposer=request.user
        ).first()
        if not proposal:
            raise PermissionDenied("پیشنهاد پیدا نشد.")
        if proposal.status != InvestmentProposal.Status.DRAFT:
            raise ValidationError("فقط پیشنهاد پیش‌نویس قابل ارسال است.")
        campaign = InvestmentCampaign.objects.select_for_update().filter(
            idea=proposal.idea, is_active=True
        ).first()
        if not campaign or not proposal.idea.seeking_investment:
            raise ValidationError("این ایده کمپین فعال سرمایه‌پذیری ندارد.")
        if proposal.idea.status != "published" or proposal.idea.visibility != "public":
            raise ValidationError("این ایده در حال حاضر برای سرمایه‌گذاری عمومی نیست.")
        if proposal.currency != "IRR":
            raise ValidationError("واحد پول کمپین در نسخه فعلی ریال ایران است.")
        if proposal.amount < campaign.minimum_contribution:
            raise ValidationError("مبلغ پیشنهاد کمتر از حداقل مشارکت کمپین است.")
        if campaign.maximum_contribution is not None and proposal.amount > campaign.maximum_contribution:
            raise ValidationError("مبلغ پیشنهاد بیشتر از حداکثر مشارکت کمپین است.")
        from django.db.models import Sum
        total = InvestmentProposal.objects.filter(
            idea=proposal.idea, currency="IRR",
            status__in=[InvestmentProposal.Status.SUBMITTED, InvestmentProposal.Status.UNDER_REVIEW,
                        InvestmentProposal.Status.ACCEPTED]
        ).aggregate(total=Sum("amount"))["total"] or 0
        if total + proposal.amount > campaign.target_amount:
            raise ValidationError("ظرفیت باقی‌مانده کمپین برای این مبلغ کافی نیست.")
        proposal.status = InvestmentProposal.Status.SUBMITTED
        proposal.save(update_fields=["status", "updated_at"])
        return Response(InvestmentProposalSerializer(proposal).data)


class InvestmentProposalTransitionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        proposal = InvestmentProposal.objects.select_for_update().select_related("idea", "proposer").filter(
            public_id=public_id
        ).first()
        if not proposal:
            raise ValidationError("پیشنهاد پیدا نشد.")
        action = request.data.get("action")
        note = str(request.data.get("note", "")).strip()
        if len(note) > 500:
            raise ValidationError({"note": "یادداشت نباید بیشتر از ۵۰۰ نویسه باشد."})
        old_status = proposal.status
        if request.user.id == proposal.proposer_id:
            if action != "withdraw" or old_status not in [InvestmentProposal.Status.SUBMITTED, InvestmentProposal.Status.UNDER_REVIEW]:
                raise PermissionDenied("سرمایه‌گذار فقط می‌تواند پیشنهاد ارسال‌شده یا در حال بررسی خودش را پس بگیرد.")
            new_status = InvestmentProposal.Status.WITHDRAWN
        elif request.user.id == proposal.idea.owner_id:
            transitions = {
                "review": (InvestmentProposal.Status.SUBMITTED, InvestmentProposal.Status.UNDER_REVIEW),
                "accept": (InvestmentProposal.Status.UNDER_REVIEW, InvestmentProposal.Status.ACCEPTED),
                "reject": ((InvestmentProposal.Status.SUBMITTED, InvestmentProposal.Status.UNDER_REVIEW), InvestmentProposal.Status.REJECTED),
            }
            if action not in transitions:
                raise ValidationError("عملیات وضعیت معتبر نیست.")
            allowed_from, new_status = transitions[action]
            valid = old_status in allowed_from if isinstance(allowed_from, tuple) else old_status == allowed_from
            if not valid:
                raise ValidationError("تغییر وضعیت از این مرحله مجاز نیست.")
        else:
            raise PermissionDenied("فقط سرمایه‌گذار پیشنهاد یا مالک ایده می‌تواند وضعیت آن را تغییر دهد.")
        proposal.status = new_status
        proposal.save(update_fields=["status", "updated_at"])
        event = InvestmentProposalEvent.objects.create(proposal=proposal, actor=request.user,
            from_status=old_status, to_status=new_status, note=note)
        return Response({"proposal": InvestmentProposalSerializer(proposal).data,
                         "event": InvestmentProposalEventSerializer(event).data})
