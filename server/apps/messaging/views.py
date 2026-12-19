from django.contrib.auth import get_user_model
from django.http import FileResponse
from django.db import transaction
from django.db.models import Q, Max
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.exceptions import NotFound, ValidationError, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Conversation, Participant, Message, CommunityGroup, MessageAttachment
from .serializers import ConversationSerializer, MessageSerializer, MessageAttachmentUploadSerializer, MessageAttachmentSerializer
from .scanning import scan_message_attachment

User = get_user_model()

class ConversationListCreateView(generics.ListCreateAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Conversation.objects.filter(participants__user=self.request.user, participants__is_active=True).distinct().prefetch_related("participants__user")
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        ids = request.data.get("participant_ids", [])
        if not isinstance(ids, list) or not ids or len(ids) > 20:
            raise ValidationError({"participant_ids": "حداقل یک و حداکثر ۲۰ عضو دیگر مشخص کن."})
        users = list(User.objects.filter(public_id__in=ids))
        if len(users) != len(set(ids)) or request.user in users:
            raise ValidationError({"participant_ids": "شناسه اعضا نامعتبر یا تکراری است."})
        conversation = Conversation.objects.create(created_by=request.user, title=request.data.get("title", "")[:160])
        Participant.objects.create(conversation=conversation, user=request.user)
        Participant.objects.bulk_create([Participant(conversation=conversation, user=user) for user in users])
        return Response(ConversationSerializer(conversation).data, status=201)

class MessageListCreateView(generics.ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_conversation(self):
        try:
            conversation = Conversation.objects.get(public_id=self.kwargs["public_id"])
            Participant.objects.get(conversation=conversation, user=self.request.user, is_active=True)
            return conversation
        except (Conversation.DoesNotExist, Participant.DoesNotExist):
            raise NotFound("گفتگو پیدا نشد.")
    def get_queryset(self):
        return Message.objects.filter(conversation=self.get_conversation(), deleted_at__isnull=True).select_related("sender")
    def perform_create(self, serializer):
        conversation = self.get_conversation()
        body = serializer.validated_data["body"].strip()
        if not body: raise ValidationError({"body": "متن پیام نمی‌تواند خالی باشد."})
        serializer.save(conversation=conversation, sender=self.request.user)
        conversation.updated_at = timezone.now()
        conversation.save(update_fields=["updated_at"])

class MessageDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try: message = Message.objects.select_related("conversation").get(public_id=public_id, deleted_at__isnull=True)
        except Message.DoesNotExist: raise NotFound("پیام پیدا نشد.")
        if not Participant.objects.filter(conversation=message.conversation, user=request.user, is_active=True).exists():
            raise NotFound("پیام پیدا نشد.")
        if message.sender_id != request.user.id: raise PermissionDenied("فقط فرستنده می‌تواند پیام را ویرایش کند.")
        body = str(request.data.get("body", "")).strip()
        if not body or len(body) > 5000: raise ValidationError({"body": "متن پیام باید بین ۱ تا ۵۰۰۰ نویسه باشد."})
        message.body = body
        message.edited_at = timezone.now()
        message.save(update_fields=["body", "edited_at"])
        return Response(MessageSerializer(message).data)
    def delete(self, request, public_id):
        try: message = Message.objects.select_related("conversation").get(public_id=public_id, deleted_at__isnull=True)
        except Message.DoesNotExist: raise NotFound("پیام پیدا نشد.")
        if not Participant.objects.filter(conversation=message.conversation, user=request.user, is_active=True).exists():
            raise NotFound("پیام پیدا نشد.")
        if message.sender_id != request.user.id: raise PermissionDenied("فقط فرستنده می‌تواند پیام را حذف کند.")
        message.deleted_at = timezone.now()
        message.save(update_fields=["deleted_at"])
        return Response(status=204)

class ConversationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try: participant = Participant.objects.get(conversation__public_id=public_id, user=request.user, is_active=True)
        except Participant.DoesNotExist: raise NotFound("گفتگو پیدا نشد.")
        participant.last_read_at = timezone.now()
        participant.save(update_fields=["last_read_at"])
        return Response({"detail": "گفتگو خوانده‌شده علامت خورد."})


class SyncCityCommunityView(APIView):
    """با اجازه کاربر، عضویت او را با شهر ثبت‌شده هماهنگ می‌کند."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        user = request.user
        if not user.auto_join_city_groups:
            return Response({"joined": 0, "detail": "عضویت خودکار گپ‌های شهری فعال نیست."})
        city = (user.city or "").strip()
        if not city:
            raise ValidationError({"city": "ابتدا شهر خود را در پروفایل ثبت کن."})

        groups = CommunityGroup.objects.filter(is_active=True, city__iexact=city).select_related("conversation")
        joined = 0
        for group in groups:
            participant, created = Participant.objects.get_or_create(
                conversation=group.conversation, user=user,
                defaults={"is_active": True}
            )
            if not participant.is_active:
                participant.is_active = True
                participant.save(update_fields=["is_active"])
                created = True
            if created:
                joined += 1
        return Response({"joined": joined, "city": city,
                         "detail": "گپ‌های فعال شهر با عضویت شما هماهنگ شدند."})


class CommunityGroupListView(APIView):
    """فهرست گروه‌های عمومی فعال را بدون نمایش اطلاعات اعضا ارائه می‌کند."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        groups = CommunityGroup.objects.filter(
            is_active=True
        ).select_related("conversation").order_by("group_type", "city")
        results = []
        for group in groups:
            results.append({
                "public_id": str(group.conversation.public_id),
                "title": group.conversation.title,
                "group_type": group.group_type,
                "group_type_label": group.get_group_type_display(),
                "city": group.city or None,
                "member_count": Participant.objects.filter(
                    conversation=group.conversation, is_active=True
                ).count(),
            })
        return Response(results)


class InvestmentConversationView(APIView):
    """گفتگوی اختصاصی بین صاحب ایده و سرمایه‌گذارِ پیشنهاددهنده."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, proposal_id):
        from apps.investments.models import InvestmentProposal
        proposal = InvestmentProposal.objects.select_related("idea", "proposer").filter(
            public_id=proposal_id
        ).first()
        if not proposal:
            raise NotFound("پیشنهاد سرمایه‌گذاری پیدا نشد.")

        owner = proposal.idea.owner
        investor = proposal.proposer
        if request.user.id not in [owner.id, investor.id]:
            raise NotFound("گفتگو پیدا نشد.")
        if proposal.status not in [
            InvestmentProposal.Status.SUBMITTED,
            InvestmentProposal.Status.UNDER_REVIEW,
            InvestmentProposal.Status.ACCEPTED,
        ]:
            raise ValidationError("برای این پیشنهاد هنوز امکان شروع گفتگو وجود ندارد.")

        conversation = Conversation.objects.filter(
            conversation_type=Conversation.ConversationType.INVESTMENT,
            context_public_id=proposal.public_id,
        ).first()
        if conversation is None:
            conversation = Conversation.objects.create(
                created_by=request.user,
                title="گفتگوی سرمایه‌گذاری: " + proposal.idea.title[:120],
                conversation_type=Conversation.ConversationType.INVESTMENT,
                context_public_id=proposal.public_id,
            )
            Participant.objects.get_or_create(conversation=conversation, user=owner)
            Participant.objects.get_or_create(conversation=conversation, user=investor)

        return Response(ConversationSerializer(conversation).data, status=200)


class TeamConversationView(APIView):
    """گفتگوی اعضای تأییدشده یک تیم."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, team_id):
        from apps.teams.models import Team, TeamMembership
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        member_ids = list(TeamMembership.objects.filter(team=team).values_list("user_id", flat=True))
        allowed_ids = set(member_ids + [team.owner_id])
        if request.user.id not in allowed_ids:
            raise NotFound("گفتگو پیدا نشد.")

        conversation, created = Conversation.objects.get_or_create(
            conversation_type=Conversation.ConversationType.TEAM,
            context_public_id=team.public_id,
            defaults={
                "created_by": request.user,
                "title": "گفتگوی تیم: " + team.title[:130],
            },
        )
        # عضویت فعلی تیم مرجع دسترسی به گفتگوی تیم است؛ اعضای حذف‌شده
        # نباید صرفاً به‌دلیل Participant قدیمی همچنان پیام‌ها را ببینند.
        Participant.objects.filter(
            conversation=conversation, is_active=True
        ).exclude(user_id__in=allowed_ids).update(is_active=False)
        for user_id in allowed_ids:
            participant, _ = Participant.objects.get_or_create(
                conversation=conversation, user_id=user_id,
                defaults={"is_active": True},
            )
            if not participant.is_active:
                participant.is_active = True
                participant.save(update_fields=["is_active"])
        return Response(ConversationSerializer(conversation).data, status=201 if created else 200)


class ServiceRequestConversationView(APIView):
    """گفتگوی خصوصی بین ثبت‌کننده درخواست خدمت و ارائه‌دهنده."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, request_id):
        from apps.experts.models import ServiceRequest
        service_request = ServiceRequest.objects.select_related(
            "customer", "listing", "listing__provider"
        ).filter(public_id=request_id).first()
        if not service_request:
            raise NotFound("درخواست خدمت پیدا نشد.")

        customer = service_request.customer
        provider = service_request.listing.provider
        if request.user.id not in [customer.id, provider.id]:
            raise NotFound("گفتگو پیدا نشد.")
        if service_request.status in [
            ServiceRequest.Status.REJECTED,
            ServiceRequest.Status.CANCELLED,
        ]:
            raise NotFound("گفتگو پیدا نشد.")

        conversation, created = Conversation.objects.get_or_create(
            conversation_type=Conversation.ConversationType.SERVICE,
            context_public_id=service_request.public_id,
            defaults={
                "created_by": request.user,
                "title": "گفتگوی خدمت: " + service_request.listing.title[:130],
            },
        )
        Participant.objects.get_or_create(conversation=conversation, user=customer)
        Participant.objects.get_or_create(conversation=conversation, user=provider)
        return Response(ConversationSerializer(conversation).data, status=201 if created else 200)


class CreateCommunityGroupView(APIView):
    """کاربران می‌توانند گروه عمومی تازه بسازند."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        title = str(request.data.get("title", "")).strip()
        description = str(request.data.get("description", "")).strip()
        group_type = request.data.get("group_type", CommunityGroup.GroupType.TOPIC)
        city = str(request.data.get("city", "")).strip()
        allowed_types = {choice[0] for choice in CommunityGroup.GroupType.choices}
        if len(title) < 3 or len(title) > 160:
            raise ValidationError({"title": "عنوان گروه باید بین ۳ تا ۱۶۰ نویسه باشد."})
        if group_type not in allowed_types:
            raise ValidationError({"group_type": "نوع گروه معتبر نیست."})
        if len(description) > 2000 or len(city) > 100:
            raise ValidationError("توضیحات یا نام شهر بیش از حد مجاز است.")

        conversation = Conversation.objects.create(
            created_by=request.user,
            title=title,
            conversation_type=Conversation.ConversationType.GROUP,
        )
        Participant.objects.create(conversation=conversation, user=request.user)
        group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=request.user,
            group_type=group_type,
            city=city,
            description=description,
        )
        return Response({
            "public_id": str(conversation.public_id),
            "title": conversation.title,
            "description": group.description,
            "group_type": group.group_type,
            "city": group.city or None,
            "created_by": str(request.user.public_id),
            "detail": "گروه ساخته شد.",
        }, status=201)


class JoinCommunityGroupView(APIView):
    """عضویت کاربر در گروه عمومی فعال."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        group = CommunityGroup.objects.filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        participant, created = Participant.objects.get_or_create(
            conversation=group.conversation,
            user=request.user,
            defaults={"is_active": True},
        )
        if not participant.is_active:
            participant.is_active = True
            participant.save(update_fields=["is_active"])
        return Response({
            "joined": True,
            "already_member": not created,
            "group_id": str(group.conversation.public_id),
        }, status=200)


class PersonalizedCommunitySuggestionsView(APIView):
    """پیشنهاد گروه و متخصص با رضایت روشن کاربر و اطلاعات پروفایل."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        if not user.allow_personalized_recommendations:
            return Response({
                "enabled": False,
                "detail": "برای دریافت پیشنهادهای شخصی، ابتدا این قابلیت را در تنظیمات حساب فعال کن.",
                "groups": [],
                "experts": [],
            })

        groups = CommunityGroup.objects.filter(is_active=True).select_related(
            "conversation"
        )
        if user.city:
            groups = groups.filter(Q(city__iexact=user.city) | Q(city=""))
        group_results = [{
            "public_id": str(group.conversation.public_id),
            "title": group.conversation.title,
            "group_type": group.group_type,
            "city": group.city or None,
            "reason": "متناسب با شهر ثبت‌شده در پروفایل" if group.city and group.city.lower() == user.city.lower() else "گروه عمومی",
        } for group in groups[:10]]

        expert_results = []
        try:
            profile = user.expert_profile
            skills = profile.skills if isinstance(profile.skills, list) else []
        except Exception:
            skills = []

        if skills:
            from apps.experts.models import ExpertProfile
            experts = ExpertProfile.objects.filter(
                is_available=True, user__is_active=True
            ).exclude(user=user)
            matching = []
            for expert in experts:
                common_skills = sorted(set(skills) & set(expert.skills or []))
                if common_skills:
                    matching.append({
                        "public_id": str(expert.public_id),
                        "display_name": expert.user.display_name or expert.user.username,
                        "headline": expert.headline,
                        "matching_skills": common_skills[:5],
                        "reason": "مهارت‌های مشترک در پروفایل",
                    })
            expert_results = matching[:10]

        return Response({
            "enabled": True,
            "based_on": ["شهر"] + (["مهارت‌های ثبت‌شده"] if skills else []),
            "groups": group_results,
            "experts": expert_results,
        })


class MessageAttachmentListCreateView(APIView):
    """فهرست و آپلود پیوست‌های پیام؛ دسترسی فقط برای اعضای فعال گپ."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "message_attachment_upload"

    def get_throttles(self):
        # فهرست‌خوانی گپ را محدود نکن؛ فقط آپلود فایل نرخ مستقل دارد.
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    def get_message_for_member(self, request, conversation_id, message_id):
        try:
            message = Message.objects.select_related("conversation").get(
                public_id=message_id,
                conversation__public_id=conversation_id,
                deleted_at__isnull=True,
            )
        except Message.DoesNotExist:
            raise NotFound("پیام پیدا نشد.")
        if not Participant.objects.filter(
            conversation=message.conversation, user=request.user, is_active=True
        ).exists():
            raise NotFound("پیام پیدا نشد.")
        return message

    def get(self, request, conversation_id, message_id):
        message = self.get_message_for_member(request, conversation_id, message_id)
        attachments = message.attachments.filter(deleted_at__isnull=True).filter(
            Q(scan_status=MessageAttachment.ScanStatus.CLEAN) |
            Q(uploaded_by=request.user)
        ).order_by("created_at")
        return Response(MessageAttachmentSerializer(attachments, many=True).data)

    def post(self, request, conversation_id, message_id):
        message = self.get_message_for_member(request, conversation_id, message_id)
        if message.sender_id != request.user.id:
            raise NotFound("پیام پیدا نشد.")
        serializer = MessageAttachmentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uploaded_file = serializer.validated_data["file"]
        original_name = uploaded_file.name.replace("\\", "/").split("/")[-1][:255]
        extension = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
        safe_types = {
            "pdf": "application/pdf",
            "png": "image/png",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "webp": "image/webp",
            "txt": "text/plain",
            "csv": "text/csv",
        }
        attachment = MessageAttachment.objects.create(
            message=message,
            uploaded_by=request.user,
            file=uploaded_file,
            original_name=original_name,
            content_type=safe_types.get(extension, "application/octet-stream"),
            size=uploaded_file.size,
            scan_status=MessageAttachment.ScanStatus.PENDING,
        )
        scan_message_attachment(attachment)
        attachment.refresh_from_db()
        return Response(MessageAttachmentSerializer(attachment).data, status=201)


class MessageAttachmentDownloadView(APIView):
    """دانلود فقط برای عضو فعال و فقط پس از تأیید اسکن امنیتی."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        try:
            attachment = MessageAttachment.objects.select_related(
                "message", "message__conversation"
            ).get(
                public_id=public_id,
                deleted_at__isnull=True,
                scan_status=MessageAttachment.ScanStatus.CLEAN,
            )
        except MessageAttachment.DoesNotExist:
            raise NotFound("پیوست پیدا نشد.")
        if not Participant.objects.filter(
            conversation=attachment.message.conversation,
            user=request.user,
            is_active=True,
        ).exists():
            raise NotFound("پیوست پیدا نشد.")
        try:
            stream = attachment.file.open("rb")
        except (FileNotFoundError, OSError):
            raise NotFound("فایل پیوست در دسترس نیست.")
        response = FileResponse(
            stream,
            as_attachment=True,
            filename=attachment.original_name,
            content_type="application/octet-stream",
        )
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class MessageAttachmentDeleteView(APIView):
    """حذف پیوست فقط توسط بارگذار آن؛ فایل از فضای خصوصی پاک می‌شود."""

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, public_id):
        try:
            attachment = MessageAttachment.objects.select_related(
                "message", "message__conversation"
            ).get(public_id=public_id, deleted_at__isnull=True)
        except MessageAttachment.DoesNotExist:
            raise NotFound("پیوست پیدا نشد.")
        if not Participant.objects.filter(
            conversation=attachment.message.conversation,
            user=request.user,
            is_active=True,
        ).exists():
            raise NotFound("پیوست پیدا نشد.")
        if attachment.uploaded_by_id != request.user.id:
            raise NotFound("پیوست پیدا نشد.")
        attachment.file.delete(save=False)
        attachment.deleted_at = timezone.now()
        attachment.save(update_fields=["deleted_at"])
        return Response(status=204)
