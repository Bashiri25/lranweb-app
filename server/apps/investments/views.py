from django.db import transaction, models
from django.db.models import Sum
from django.db.models import OuterRef, Subquery
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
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
        serializer.save()


class InvestmentProposalEventListView(generics.ListAPIView):
    """Only the investor and the idea owner can inspect a proposal's audit trail."""
    serializer_class = InvestmentProposalEventSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        proposal = InvestmentProposal.objects.filter(
            public_id=self.kwargs["public_id"]
        ).only("id", "proposer_id", "idea__owner_id").first()
        if not proposal:
            raise NotFound("رویدادهای پیشنهاد پیدا نشد.")
        if proposal.proposer_id != self.request.user.id and proposal.idea.owner_id != self.request.user.id:
            # Hide the existence of another user's proposal.
            raise NotFound("رویدادهای پیشنهاد پیدا نشد.")
        return InvestmentProposalEvent.objects.filter(
            proposal=proposal
        ).select_related("actor", "proposal").order_by("-created_at", "-pk")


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

    def put(self, request, public_id):
        idea = Idea.objects.filter(public_id=public_id, owner=request.user).first()
        if not idea:
            raise PermissionDenied("فقط مالک ایده می‌تواند کمپین را تنظیم کند.")
        if not idea.seeking_investment:
            raise ValidationError("ابتدا پذیرش سرمایه‌گذاری را برای ایده فعال کنید.")
        campaign = InvestmentCampaign.objects.filter(idea=idea).first()
        created = campaign is None
        serializer = InvestmentCampaignSerializer(campaign, data=request.data, partial=True) if campaign else InvestmentCampaignSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        target = values.get("target_amount", campaign.target_amount if campaign else None)
        minimum = values.get("minimum_contribution", campaign.minimum_contribution if campaign else 1)
        maximum = values.get("maximum_contribution", campaign.maximum_contribution if campaign else None)
        if target is None or target < 1 or minimum < 1 or (maximum is not None and maximum < minimum):
            raise ValidationError("مقادیر هدف و بازه مشارکت معتبر نیستند.")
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


class EquityTransferListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"

    def get_queryset(self):
        from .models import EquityTransfer
        return EquityTransfer.objects.filter(
            models.Q(from_holder=self.request.user) |
            models.Q(to_holder=self.request.user) |
            models.Q(idea__owner=self.request.user)
        ).select_related("idea", "from_holder", "to_holder")

    def get_serializer_class(self):
        from .serializers import EquityTransferSerializer
        return EquityTransferSerializer

    @transaction.atomic
    def perform_create(self, serializer):
        from .models import EquityTransfer
        idea_id = self.request.data.get("idea")
        try:
            idea = Idea.objects.select_for_update().get(pk=idea_id)
        except (Idea.DoesNotExist, ValueError, TypeError):
            raise ValidationError({"idea": "ایده معتبر نیست."})
        sender = self.request.user
        recipient = serializer.validated_data["to_holder"]
        shares = serializer.validated_data["shares"]
        if sender == recipient:
            raise ValidationError({"to_holder": "انتقال سهام به خودتان ممکن نیست."})
        if not EquityHolder.objects.filter(idea=idea, holder=sender).exists():
            raise PermissionDenied("برای انتقال باید سهام‌دار این ایده باشید.")
        latest = EquityHolder.objects.filter(idea=idea, holder=sender).order_by("-recorded_at", "-pk").first()
        pending_out = EquityTransfer.objects.filter(
            idea=idea, from_holder=sender, status=EquityTransfer.Status.PENDING
        ).aggregate(total=Sum("shares"))["total"] or 0
        if shares < 1 or shares > latest.shares - pending_out:
            raise ValidationError({"shares": "تعداد سهام در دسترس کافی نیست."})
        serializer.save(
            idea=idea, from_holder=sender,
            owner_approved=(sender.id == idea.owner_id)
        )


class EquityTransferRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        from .models import EquityTransfer
        initial = EquityTransfer.objects.filter(public_id=public_id).only("idea_id").first()
        if not initial:
            raise ValidationError("درخواست انتقال پیدا نشد.")
        # Serialize all share-ledger mutations for this idea to prevent two
        # concurrent approvals from spending the same share balance.
        Idea.objects.select_for_update().get(pk=initial.idea_id)
        transfer = EquityTransfer.objects.select_for_update().select_related("idea").get(public_id=public_id)
        if transfer.status != EquityTransfer.Status.PENDING:
            raise ValidationError("این درخواست دیگر در انتظار پاسخ نیست.")
        actor = request.user
        action = request.data.get("action")
        is_recipient = actor.id == transfer.to_holder_id
        is_owner = actor.id == transfer.idea.owner_id
        is_sender = actor.id == transfer.from_holder_id
        if action == "cancel":
            if not is_sender:
                raise PermissionDenied("فقط انتقال‌دهنده می‌تواند درخواست را لغو کند.")
            transfer.status = EquityTransfer.Status.CANCELLED
            transfer.save(update_fields=["status", "updated_at"])
            return Response({"status": transfer.status})
        if not (is_recipient or is_owner):
            raise PermissionDenied("فقط دریافت‌کننده سهام یا مالک ایده می‌تواند پاسخ دهد.")
        if action == "reject":
            transfer.status = EquityTransfer.Status.REJECTED
            transfer.save(update_fields=["status", "updated_at"])
            return Response({"status": transfer.status})
        if action != "approve":
            raise ValidationError({"action": "عملیات باید approve یا reject باشد."})
        if is_recipient:
            transfer.recipient_approved = True
        if is_owner:
            transfer.owner_approved = True
        if transfer.recipient_approved and transfer.owner_approved:
            latest = EquityHolder.objects.filter(
                idea=transfer.idea, holder=transfer.from_holder
            ).order_by("-recorded_at", "-pk").first()
            if not latest or latest.shares < transfer.shares:
                raise ValidationError("موجودی سهام انتقال‌دهنده دیگر کافی نیست.")
            recipient_latest = EquityHolder.objects.filter(
                idea=transfer.idea, holder=transfer.to_holder
            ).order_by("-recorded_at", "-pk").first()
            EquityChange.objects.create(
                idea=transfer.idea, actor=actor, holder=transfer.from_holder,
                change_amount=-transfer.shares, reason="انتقال سهام: " + transfer.note
            )
            EquityChange.objects.create(
                idea=transfer.idea, actor=actor, holder=transfer.to_holder,
                change_amount=transfer.shares, reason="دریافت سهام: " + transfer.note
            )
            EquityHolder.objects.create(
                idea=transfer.idea, holder=transfer.from_holder,
                shares=latest.shares-transfer.shares, recorded_by=actor, note="انتقال سهام"
            )
            EquityHolder.objects.create(
                idea=transfer.idea, holder=transfer.to_holder,
                shares=(recipient_latest.shares if recipient_latest else 0)+transfer.shares,
                share_class=latest.share_class, recorded_by=actor, note="دریافت سهام"
            )
            transfer.status = EquityTransfer.Status.COMPLETED
        transfer.save(update_fields=["recipient_approved", "owner_approved", "status", "updated_at"])
        return Response({"status": transfer.status, "recipient_approved": transfer.recipient_approved,
                         "owner_approved": transfer.owner_approved})
