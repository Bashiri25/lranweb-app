import hashlib
import secrets
from datetime import timedelta

from django.http import FileResponse
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q, Max, Count, F, Prefetch
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import generics, permissions
from rest_framework.exceptions import NotFound, ValidationError, PermissionDenied, Throttled
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Conversation, Participant, Message, MessageEdit, MessageAttachment, MessagePin, MessageReaction, CommunityGroup, CommunityGroupInvite, MessageReport
from .serializers import CommunityGroupMemberSerializer, ConversationSerializer, MessageSerializer
from apps.documents.models import SecureDocument, DocumentAuditLog
from apps.notifications.models import Notification

User = get_user_model()


def user_can_access_conversation(user, conversation):
    """عضویت فعال به‌تنهایی کافی نیست؛ عضویت جاری تیم نیز باید معتبر باشد."""
    participant_is_active = Participant.objects.filter(
        conversation=conversation,
        user=user,
        is_active=True,
    ).exists()
    if not participant_is_active:
        return False
    if conversation.conversation_type == Conversation.ConversationType.TEAM:
        from apps.teams.models import Team, TeamMembership
        team = Team.objects.filter(public_id=conversation.context_public_id).first()
        if not team:
            return False
        return team.owner_id == user.id or TeamMembership.objects.filter(
            team=team,
            user=user,
        ).exists()
    if conversation.conversation_type == Conversation.ConversationType.INVESTMENT:
        from apps.investments.models import InvestmentProposal
        proposal = InvestmentProposal.objects.filter(public_id=conversation.context_public_id).first()
        return bool(proposal and proposal.status in [
            InvestmentProposal.Status.SUBMITTED,
            InvestmentProposal.Status.UNDER_REVIEW,
            InvestmentProposal.Status.ACCEPTED,
        ] and user.id in [proposal.idea.owner_id, proposal.proposer_id])
    if conversation.conversation_type == Conversation.ConversationType.SERVICE:
        from apps.experts.models import ServiceRequest
        service_request = ServiceRequest.objects.select_related("listing").filter(
            public_id=conversation.context_public_id
        ).first()
        return bool(service_request and service_request.status in [
            ServiceRequest.Status.PENDING,
            ServiceRequest.Status.ACCEPTED,
        ] and user.id in [service_request.customer_id, service_request.listing.provider_id])
    return True


class ConversationListCreateView(generics.ListCreateAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        conversations = Conversation.objects.filter(
            participants__user=self.request.user,
            participants__is_active=True,
        )
        from apps.teams.models import Team, TeamMembership
        current_team_ids = Team.objects.filter(
            Q(owner=self.request.user) | Q(memberships__user=self.request.user)
        ).values("public_id")
        from apps.investments.models import InvestmentProposal
        from apps.experts.models import ServiceRequest
        valid_investment_ids = InvestmentProposal.objects.filter(
            status__in=[
                InvestmentProposal.Status.SUBMITTED,
                InvestmentProposal.Status.UNDER_REVIEW,
                InvestmentProposal.Status.ACCEPTED,
            ]
        ).filter(Q(idea__owner=self.request.user) | Q(proposer=self.request.user)).values("public_id")
        valid_service_ids = ServiceRequest.objects.filter(
            status__in=[ServiceRequest.Status.PENDING, ServiceRequest.Status.ACCEPTED]
        ).filter(Q(customer=self.request.user) | Q(listing__provider=self.request.user)).values("public_id")
        conversations = conversations.filter(
            (~Q(conversation_type=Conversation.ConversationType.TEAM)
             | Q(context_public_id__in=current_team_ids))
            & (~Q(conversation_type=Conversation.ConversationType.INVESTMENT)
               | Q(context_public_id__in=valid_investment_ids))
            & (~Q(conversation_type=Conversation.ConversationType.SERVICE)
               | Q(context_public_id__in=valid_service_ids))
        )
        return conversations.annotate(
            unread_count=Count(
                "messages",
                filter=(
                    Q(messages__deleted_at__isnull=True)
                    & ~Q(messages__sender=self.request.user)
                    & (
                        Q(participants__last_read_at__isnull=True)
                        | Q(messages__created_at__gt=F("participants__last_read_at"))
                    )
                ),
                distinct=True,
            )
        ).distinct().order_by("-updated_at", "-pk").prefetch_related(
            "participants__user",
            Prefetch(
                "messages",
                queryset=Message.objects.filter(
                    deleted_at__isnull=True
                ).select_related(
                    "sender", "reply_to", "reply_to__sender"
                ).prefetch_related(
                    "reactions", "attachments__document"
                ).order_by("-created_at", "-pk")[:1],
                to_attr="latest_messages",
            ),
        )
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        ids = request.data.get("participant_ids", [])
        if not isinstance(ids, list) or not ids or len(ids) > 20:
            raise ValidationError({"participant_ids": "حداقل یک و حداکثر ۲۰ عضو دیگر مشخص کن."})
        if any(not isinstance(value, str) for value in ids) or len(ids) != len(set(ids)):
            raise ValidationError({"participant_ids": "شناسه اعضا باید معتبر و بدون تکرار باشد."})
        users = list(User.objects.filter(public_id__in=ids))
        if len(users) != len(ids) or request.user in users:
            raise ValidationError({"participant_ids": "شناسه اعضا نامعتبر است یا خودت را انتخاب کرده‌ای."})
        title = request.data.get("title", "")
        if not isinstance(title, str) or len(title) > 160:
            raise ValidationError({"title": "عنوان گفتگو باید متن و حداکثر ۱۶۰ نویسه باشد."})
        conversation_type = (
            Conversation.ConversationType.PRIVATE if len(users) == 1
            else Conversation.ConversationType.GROUP
        )
        conversation = Conversation.objects.create(
            created_by=request.user, title=title.strip(), conversation_type=conversation_type
        )
        Participant.objects.create(conversation=conversation, user=request.user)
        Participant.objects.bulk_create([Participant(conversation=conversation, user=user) for user in users])
        return Response(ConversationSerializer(conversation).data, status=201)

class MessageListCreateView(generics.ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_conversation(self):
        try:
            conversation = Conversation.objects.get(public_id=self.kwargs["public_id"])
            if not user_can_access_conversation(self.request.user, conversation):
                raise NotFound("گفتگو پیدا نشد.")
            return conversation
        except (Conversation.DoesNotExist, Participant.DoesNotExist):
            raise NotFound("گفتگو پیدا نشد.")
    def get_queryset(self):
        return Message.objects.filter(conversation=self.get_conversation(), deleted_at__isnull=True).select_related("sender", "reply_to", "reply_to__sender").prefetch_related("reactions", "attachments__document")
    @transaction.atomic
    def perform_create(self, serializer):
        # قفل ردیف کاربر باعث می‌شود ارسال‌های هم‌زمان همین حساب پشت سر هم بررسی شوند.
        User.objects.select_for_update().get(pk=self.request.user.pk)
        conversation = self.get_conversation()
        group = CommunityGroup.objects.filter(conversation=conversation).first()
        if group and not group.is_active:
            raise ValidationError("این گروه بایگانی شده و امکان ارسال پیام جدید در آن وجود ندارد.")
        reply_to_public_id = serializer.validated_data.pop("reply_to_id", None)
        reply_to = None
        if reply_to_public_id is not None:
            reply_to = Message.objects.filter(
                public_id=reply_to_public_id,
                conversation=conversation,
                deleted_at__isnull=True,
            ).first()
            if not reply_to:
                raise ValidationError({
                    "reply_to_id": "پیام مرجع پیدا نشد یا متعلق به این گفتگو نیست."
                })

        body = serializer.validated_data["body"].strip()
        if not body:
            raise ValidationError({"body": "متن پیام نمی‌تواند خالی باشد."})

        now = timezone.now()
        recent_messages = Message.objects.filter(
            sender_id=self.request.user.pk,
            created_at__gte=now - timedelta(minutes=1),
        ).order_by("created_at")
        if recent_messages.count() >= 10:
            oldest = recent_messages.values_list("created_at", flat=True).first()
            wait_seconds = max(1, int((oldest + timedelta(minutes=1) - now).total_seconds()))
            raise Throttled(
                wait=wait_seconds,
                detail="در هر دقیقه حداکثر ۱۰ پیام می‌توانی ارسال کنی.",
            )

        message = serializer.save(conversation=conversation, sender=self.request.user, reply_to=reply_to)
        recipients = Participant.objects.filter(
            conversation=conversation,
            is_active=True,
        ).filter(
            Q(is_muted=False) | Q(muted_until__lte=now)
        ).exclude(user_id=self.request.user.pk).values_list("user_id", flat=True)
        notification_title = (
            f"پیام جدید در {conversation.title}"
            if conversation.title else "پیام جدید در گفتگوی شما"
        )
        Notification.objects.bulk_create([
            Notification(
                recipient_id=recipient_id,
                actor=self.request.user,
                notification_type=Notification.Type.MESSAGE,
                title=notification_title[:180],
                body="پیام جدیدی در گفتگوی شما ارسال شده است.",
                target_type="conversation",
                target_id=str(conversation.public_id),
            )
            for recipient_id in recipients
        ])
        Participant.objects.filter(
            conversation=conversation,
            user=self.request.user,
            is_active=True,
        ).update(last_active_at=now)
        conversation.updated_at = now
        conversation.save(update_fields=["updated_at"])

class MessageDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        try:
            message = Message.objects.select_for_update().select_related("conversation").prefetch_related("reactions").get(
                public_id=public_id,
                deleted_at__isnull=True,
            )
        except Message.DoesNotExist:
            raise NotFound("پیام پیدا نشد.")
        if not user_can_access_conversation(request.user, message.conversation):
            raise NotFound("پیام پیدا نشد.")
        if message.sender_id != request.user.id:
            raise PermissionDenied("فقط فرستنده می‌تواند پیام را ویرایش کند.")
        body = str(request.data.get("body", "")).strip()
        if not body or len(body) > 5000:
            raise ValidationError({"body": "متن پیام باید بین ۱ تا ۵۰۰۰ نویسه باشد."})
        if body != message.body:
            MessageEdit.objects.create(
                message=message,
                editor=request.user,
                previous_body=message.body,
            )
            message.body = body
            message.edited_at = timezone.now()
            message.save(update_fields=["body", "edited_at"])
        return Response(MessageSerializer(message, context={"request": request}).data)

    @transaction.atomic
    def delete(self, request, public_id):
        try: message = Message.objects.select_for_update().select_related("conversation").get(public_id=public_id, deleted_at__isnull=True)
        except Message.DoesNotExist: raise NotFound("پیام پیدا نشد.")
        if not user_can_access_conversation(request.user, message.conversation):
            raise NotFound("پیام پیدا نشد.")
        if message.sender_id != request.user.id: raise PermissionDenied("فقط فرستنده می‌تواند پیام را حذف کند.")
        message.deleted_at = timezone.now()
        message.save(update_fields=["deleted_at"])
        MessagePin.objects.filter(message=message).delete()
        return Response(status=204)

class ConversationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        conversation = Conversation.objects.filter(public_id=public_id).first()
        if not conversation or not user_can_access_conversation(request.user, conversation):
            raise NotFound("گفتگو پیدا نشد.")
        participant = Participant.objects.get(
            conversation=conversation,
            user=request.user,
            is_active=True,
        )
        participant.last_read_at = timezone.now()
        participant.last_active_at = participant.last_read_at
        participant.save(update_fields=["last_read_at", "last_active_at"])
        return Response({"detail": "گفتگو خوانده‌شده علامت خورد."})


class SyncCityCommunityView(APIView):
    """عضویت گروه‌ها فقط با دعوت‌نامه انجام می‌شود؛ عضویت خودکار شهری غیرفعال است."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        return Response({
            "joined": 0,
            "detail": "برای حفظ حریم خصوصی، عضویت در گفتگوها فقط با دعوت‌نامه انجام می‌شود.",
        })


class CommunityGroupListView(APIView):
    """فهرست گروه‌های عمومی فعال را بدون نمایش اطلاعات اعضا ارائه می‌کند."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        groups = CommunityGroup.objects.filter(
            is_active=True,
            is_private=False,
            conversation__participants__user=request.user,
            conversation__participants__is_active=True,
        ).select_related("conversation").annotate(
            member_count=Count(
                "conversation__participants",
                filter=Q(conversation__participants__is_active=True),
                distinct=True,
            )
        ).order_by("group_type", "city")
        results = []
        for group in groups:
            results.append({
                "public_id": str(group.conversation.public_id),
                "title": group.conversation.title,
                "group_type": group.group_type,
                "group_type_label": group.get_group_type_display(),
                "city": group.city or None,
                "member_count": group.member_count,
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

        if not Participant.objects.filter(
            conversation=conversation, user=request.user, is_active=True
        ).exists():
            raise NotFound("گفتگو پیدا نشد.")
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
        # حذف از تیم باید دسترسی گفتگوی تیم را نیز فوراً لغو کند.
        Participant.objects.filter(
            conversation=conversation,
            is_active=True,
        ).exclude(user_id__in=allowed_ids).update(is_active=False)
        for user_id in allowed_ids:
            participant, _ = Participant.objects.get_or_create(
                conversation=conversation,
                user_id=user_id,
                defaults={"is_active": True},
            )
            if not participant.is_active:
                participant.is_active = True
                participant.save(update_fields=["is_active"])
        if not Participant.objects.filter(
            conversation=conversation, user=request.user, is_active=True
        ).exists():
            raise NotFound("گفتگو پیدا نشد.")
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
        if service_request.status not in [
            ServiceRequest.Status.PENDING,
            ServiceRequest.Status.ACCEPTED,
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
        if not Participant.objects.filter(
            conversation=conversation, user=request.user, is_active=True
        ).exists():
            raise NotFound("گفتگو پیدا نشد.")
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
        is_private = request.data.get("is_private", False)
        if not isinstance(is_private, bool):
            raise ValidationError({"is_private": "مقدار خصوصی بودن گروه باید درست یا نادرست باشد."})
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
        Participant.objects.create(
            conversation=conversation, user=request.user, role=Participant.Role.ADMIN
        )
        group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=request.user,
            group_type=group_type,
            city=city,
            description=description,
            is_private=is_private,
        )
        return Response({
            "public_id": str(conversation.public_id),
            "title": conversation.title,
            "description": group.description,
            "group_type": group.group_type,
            "city": group.city or None,
            "is_private": group.is_private,
            "created_by": str(request.user.public_id),
            "detail": "گروه ساخته شد.",
        }, status=201)


class JoinCommunityGroupView(APIView):
    """عضویت مستقیم با شناسه ممنوع است تا شناسه حدسی وجود گفتگو را افشا نکند."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        # برای همه شناسه‌ها پاسخ یکسان؛ عضویت از مسیر دعوت‌نامه انجام می‌شود.
        raise NotFound("گروه پیدا نشد.")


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

        # گفتگوها هرگز به افراد غیرعضو پیشنهاد یا معرفی نمی‌شوند.
        groups = CommunityGroup.objects.none()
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


class CommunityGroupMemberRoleView(APIView):
    """مدیر گروه می‌تواند اعضا را به ناظر ارتقا دهد یا نقش ناظر را لغو کند."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def patch(self, request, public_id, user_id):
        group = CommunityGroup.objects.select_for_update().filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        actor = Participant.objects.filter(
            conversation=group.conversation, user=request.user, is_active=True
        ).first()
        if not actor:
            raise NotFound("گروه پیدا نشد.")
        if actor.role != Participant.Role.ADMIN:
            raise PermissionDenied("فقط مدیر گروه می‌تواند نقش اعضا را تغییر دهد.")
        target = Participant.objects.filter(
            conversation=group.conversation, user__public_id=user_id, is_active=True
        ).first()
        if not target:
            raise NotFound("عضو فعال پیدا نشد.")
        if target.user_id == group.created_by_id:
            raise ValidationError("نقش سازنده اصلی گروه قابل تغییر نیست.")
        role = request.data.get("role")
        if role not in [Participant.Role.MEMBER, Participant.Role.MODERATOR]:
            raise ValidationError({"role": "نقش مجاز فقط عضو یا ناظر است."})
        target.role = role
        target.save(update_fields=["role"])
        return Response({"user_id": str(target.user.public_id), "role": target.role})


class CommunityGroupMemberRemoveView(APIView):
    """مدیر یا ناظر می‌تواند عضو عادی را از گروه خارج کند."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def delete(self, request, public_id, user_id):
        group = CommunityGroup.objects.filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        actor = Participant.objects.filter(
            conversation=group.conversation, user=request.user, is_active=True
        ).first()
        if not actor:
            raise NotFound("گروه پیدا نشد.")
        if actor.role not in [Participant.Role.ADMIN, Participant.Role.MODERATOR]:
            raise PermissionDenied("فقط مدیر یا ناظر گروه می‌تواند عضو را خارج کند.")
        target = Participant.objects.filter(
            conversation=group.conversation, user__public_id=user_id, is_active=True
        ).first()
        if not target:
            raise NotFound("عضو فعال پیدا نشد.")
        if target.role in [Participant.Role.ADMIN, Participant.Role.MODERATOR]:
            raise PermissionDenied("حذف مدیر یا ناظر فقط با تغییر نقش توسط مدیر اصلی ممکن است.")
        target.is_active = False
        target.save(update_fields=["is_active"])
        return Response(status=204)


class LeaveCommunityGroupView(APIView):
    """عضو می‌تواند از گروه خارج شود؛ سازنده باید ابتدا مدیریت را منتقل کند."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        group = CommunityGroup.objects.filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        participant = Participant.objects.filter(
            conversation=group.conversation, user=request.user, is_active=True
        ).first()
        if not participant:
            raise NotFound("گروه پیدا نشد.")
        if group.created_by_id == request.user.id:
            raise ValidationError("سازنده گروه پیش از خروج باید مدیریت را به شخص دیگری منتقل کند.")
        participant.is_active = False
        participant.save(update_fields=["is_active"])
        return Response({"left": True})


class MessageReportCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        message = Message.objects.select_related("conversation").filter(
            public_id=public_id, deleted_at__isnull=True
        ).first()
        if not message:
            raise NotFound("پیام پیدا نشد.")
        if message.sender_id == request.user.id:
            raise ValidationError("نمی‌توانی پیام خودت را گزارش کنی.")
        if not user_can_access_conversation(request.user, message.conversation):
            raise NotFound("پیام پیدا نشد.")
        reason = request.data.get("reason")
        if reason not in {choice[0] for choice in MessageReport.Reason.choices}:
            raise ValidationError({"reason": "دلیل گزارش معتبر نیست."})
        details = request.data.get("details", "")
        if not isinstance(details, str) or len(details) > 1000:
            raise ValidationError({"details": "توضیحات باید متن و حداکثر ۱۰۰۰ نویسه باشد."})
        report, created = MessageReport.objects.get_or_create(
            message=message, reporter=request.user,
            defaults={"reason": reason, "details": details.strip()},
        )
        return Response({
            "report_id": report.pk, "status": report.status, "created": created,
            "detail": "گزارش ثبت شد." if created else "این پیام را قبلاً گزارش کرده‌ای.",
        }, status=201 if created else 200)


class MessageReportModerationView(APIView):
    """فهرست و تعیین تکلیف گزارش‌ها؛ فقط کارکنان مجاز به رسیدگی هستند."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        status_filter = request.query_params.get("status", MessageReport.Status.PENDING)
        allowed = {choice[0] for choice in MessageReport.Status.choices}
        if status_filter not in allowed:
            raise ValidationError({"status": "وضعیت گزارش معتبر نیست."})
        reports = MessageReport.objects.filter(status=status_filter).select_related(
            "message", "message__sender", "reporter"
        )[:100]
        return Response([{
            "id": report.pk,
            "message_id": str(report.message.public_id),
            "message_preview": report.message.body[:300],
            "sender_id": str(report.message.sender.public_id),
            "reporter_id": str(report.reporter.public_id),
            "reason": report.reason,
            "details": report.details,
            "status": report.status,
            "created_at": report.created_at,
        } for report in reports])

    @transaction.atomic
    def patch(self, request, report_id):
        report = MessageReport.objects.select_for_update().filter(pk=report_id).first()
        if not report:
            raise NotFound("گزارش پیدا نشد.")
        new_status = request.data.get("status")
        allowed = {
            MessageReport.Status.REVIEWED,
            MessageReport.Status.DISMISSED,
            MessageReport.Status.ACTIONED,
        }
        if new_status not in allowed:
            raise ValidationError({"status": "وضعیت نهایی گزارش معتبر نیست."})
        report.status = new_status
        report.reviewed_by = request.user
        report.reviewed_at = timezone.now()
        report.save(update_fields=["status", "reviewed_by", "reviewed_at"])
        return Response({
            "id": report.pk,
            "status": report.status,
            "reviewed_at": report.reviewed_at,
        })


class TransferCommunityGroupOwnershipView(APIView):
    """انتقال اتمیک مدیریت اصلی گروه به یکی از اعضای فعال."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        group = CommunityGroup.objects.select_for_update().filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")

        if group.created_by_id != request.user.id:
            if not Participant.objects.filter(
                conversation=group.conversation, user=request.user, is_active=True
            ).exists():
                raise NotFound("گروه پیدا نشد.")
            raise PermissionDenied("فقط مدیر اصلی فعلی می‌تواند مالکیت گروه را منتقل کند.")

        participants = list(
            Participant.objects.select_for_update().select_related("user")
            .filter(conversation=group.conversation, is_active=True)
            .order_by("pk")
        )
        actor = next((p for p in participants if p.user_id == request.user.id), None)
        if not actor or actor.role != Participant.Role.ADMIN:
            raise PermissionDenied("برای انتقال مدیریت باید مدیر فعال گروه باشی.")

        target_public_id = request.data.get("user_id")
        target = next(
            (p for p in participants if str(p.user.public_id) == str(target_public_id)),
            None,
        )
        if not target:
            raise NotFound("عضو فعال مقصد پیدا نشد.")
        if target.user_id == actor.user_id:
            raise ValidationError({"user_id": "مدیر فعلی نمی‌تواند مدیریت را به خودش منتقل کند."})

        # در حالت عادی فقط سازنده مدیر است؛ این مرحله داده‌های قدیمی را نیز یکدست می‌کند.
        for participant in participants:
            if participant.role == Participant.Role.ADMIN and participant.pk != target.pk:
                participant.role = Participant.Role.MEMBER
                participant.save(update_fields=["role"])

        target.role = Participant.Role.ADMIN
        target.save(update_fields=["role"])
        group.created_by = target.user
        group.save(update_fields=["created_by"])
        return Response({
            "transferred": True,
            "previous_owner_id": str(actor.user.public_id),
            "new_owner_id": str(target.user.public_id),
            "detail": "مدیریت گروه با موفقیت منتقل شد.",
        })


class CommunityGroupInviteCreateView(APIView):
    """ساخت لینک دعوت محدود و زمان‌دار؛ فقط مدیر اصلی گروه."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        group = CommunityGroup.objects.select_for_update().filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        actor = Participant.objects.filter(
            conversation=group.conversation, user=request.user, is_active=True
        ).first()
        if not actor:
            raise NotFound("گروه پیدا نشد.")
        if actor.role != Participant.Role.ADMIN or group.created_by_id != request.user.id:
            raise PermissionDenied("فقط مدیر اصلی گروه می‌تواند دعوت‌نامه بسازد.")

        expires_in_hours = request.data.get("expires_in_hours", 72)
        max_uses = request.data.get("max_uses", 1)
        if isinstance(expires_in_hours, bool) or not isinstance(expires_in_hours, int) or not 1 <= expires_in_hours <= 720:
            raise ValidationError({"expires_in_hours": "مدت اعتبار باید عددی بین ۱ تا ۷۲۰ ساعت باشد."})
        if isinstance(max_uses, bool) or not isinstance(max_uses, int) or not 1 <= max_uses <= 100:
            raise ValidationError({"max_uses": "تعداد استفاده باید عددی بین ۱ تا ۱۰۰ باشد."})

        raw_token = secrets.token_urlsafe(32)
        invite = CommunityGroupInvite.objects.create(
            group=group,
            created_by=request.user,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=timezone.now() + timedelta(hours=expires_in_hours),
            max_uses=max_uses,
        )
        return Response({
            "token": raw_token,
            "expires_at": invite.expires_at,
            "max_uses": invite.max_uses,
            "detail": "دعوت‌نامه ساخته شد؛ توکن فقط همین بار نمایش داده می‌شود.",
        }, status=201)


class JoinCommunityGroupInviteView(APIView):
    """پذیرش دعوت‌نامه با توکن یک‌بارنمایش و مصرف کنترل‌شده."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        raw_token = request.data.get("token")
        if not isinstance(raw_token, str) or not 20 <= len(raw_token) <= 128:
            raise ValidationError({"token": "توکن دعوت‌نامه معتبر نیست."})
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        invite = CommunityGroupInvite.objects.select_for_update().select_related(
            "group", "group__conversation"
        ).filter(token_hash=token_hash).first()
        if not invite or not invite.group.is_active:
            raise NotFound("دعوت‌نامه معتبر نیست.")

        participant = Participant.objects.select_for_update().filter(
            conversation=invite.group.conversation,
            user=request.user,
        ).first()
        if participant and participant.is_active:
            return Response({
                "joined": True,
                "already_member": True,
                "group_id": str(invite.group.conversation.public_id),
            })

        now = timezone.now()
        if invite.revoked_at is not None:
            raise ValidationError({"token": "این دعوت‌نامه لغو شده است."})
        if invite.expires_at <= now:
            raise ValidationError({"token": "اعتبار دعوت‌نامه تمام شده است."})
        if invite.use_count >= invite.max_uses:
            raise ValidationError({"token": "ظرفیت دعوت‌نامه تکمیل شده است."})

        if participant:
            participant.is_active = True
            participant.role = Participant.Role.MEMBER
            participant.save(update_fields=["is_active", "role"])
        else:
            Participant.objects.create(
                conversation=invite.group.conversation,
                user=request.user,
                role=Participant.Role.MEMBER,
            )

        invite.use_count += 1
        invite.save(update_fields=["use_count"])
        return Response({
            "joined": True,
            "already_member": False,
            "group_id": str(invite.group.conversation.public_id),
            "uses_remaining": invite.max_uses - invite.use_count,
        }, status=200)


class CommunityGroupInviteRevokeView(APIView):
    """لغو دعوت‌نامه توسط مدیر اصلی گروه."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id, invite_id):
        group = CommunityGroup.objects.select_for_update().filter(
            conversation__public_id=public_id
        ).first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        actor = Participant.objects.filter(
            conversation=group.conversation, user=request.user, is_active=True
        ).first()
        if not actor:
            raise NotFound("گروه پیدا نشد.")
        if actor.role != Participant.Role.ADMIN or group.created_by_id != request.user.id:
            raise PermissionDenied("فقط مدیر اصلی گروه می‌تواند دعوت‌نامه را لغو کند.")
        invite = CommunityGroupInvite.objects.select_for_update().filter(
            pk=invite_id, group=group
        ).first()
        if not invite:
            raise NotFound("دعوت‌نامه پیدا نشد.")
        if invite.revoked_at is None:
            invite.revoked_at = timezone.now()
            invite.save(update_fields=["revoked_at"])
        return Response({"revoked": True, "invite_id": invite.pk})


class MessageReactionView(APIView):
    """ثبت، مشاهده و حذف واکنش‌های مجاز برای اعضای گفتگو."""
    permission_classes = [permissions.IsAuthenticated]

    allowed_emojis = {choice[0] for choice in MessageReaction.Emoji.choices}

    def get_message(self, request, public_id):
        message = Message.objects.filter(
            public_id=public_id,
            deleted_at__isnull=True,
        ).select_related("conversation").prefetch_related("reactions").first()
        if not message or not user_can_access_conversation(request.user, message.conversation):
            raise NotFound("پیام پیدا نشد.")
        return message

    def get(self, request, public_id):
        message = self.get_message(request, public_id)
        return Response(MessageSerializer(
            message,
            context={"request": request},
        ).data["reactions"])

    def post(self, request, public_id):
        message = self.get_message(request, public_id)
        emoji = request.data.get("emoji")
        if not isinstance(emoji, str) or emoji not in self.allowed_emojis:
            raise ValidationError({"emoji": "واکنش انتخاب‌شده پشتیبانی نمی‌شود."})
        reaction, created = MessageReaction.objects.get_or_create(
            message=message,
            user=request.user,
            emoji=emoji,
        )
        return Response({
            "emoji": reaction.emoji,
            "created": created,
            "detail": "واکنش ثبت شد." if created else "این واکنش قبلاً ثبت شده است.",
        }, status=201 if created else 200)

    def delete(self, request, public_id):
        message = self.get_message(request, public_id)
        emoji = request.data.get("emoji")
        if not isinstance(emoji, str) or emoji not in self.allowed_emojis:
            raise ValidationError({"emoji": "واکنش انتخاب‌شده پشتیبانی نمی‌شود."})
        deleted, _ = MessageReaction.objects.filter(
            message=message,
            user=request.user,
            emoji=emoji,
        ).delete()
        return Response({"removed": bool(deleted)})


class MessageAttachmentView(APIView):
    """اتصال سند متعلق به فرستنده به پیام خودش."""
    permission_classes = [permissions.IsAuthenticated]

    def get_message(self, request, public_id):
        message = Message.objects.filter(
            public_id=public_id,
            deleted_at__isnull=True,
        ).select_related("conversation").first()
        if not message or not user_can_access_conversation(request.user, message.conversation):
            raise NotFound("پیام پیدا نشد.")
        if message.sender_id != request.user.id:
            raise PermissionDenied("فقط فرستنده پیام می‌تواند برای آن فایل پیوست کند.")
        return message

    @transaction.atomic
    def post(self, request, public_id):
        message = self.get_message(request, public_id)
        document_public_id = request.data.get("document_id")
        document = SecureDocument.objects.filter(
            public_id=document_public_id,
            owner=request.user,
            is_active=True,
        ).first()
        if not document:
            raise NotFound("سند متعلق به شما پیدا نشد.")
        if not document.file:
            raise ValidationError({"document_id": "این سند فایل قابل دانلود ندارد."})

        attachment, created = MessageAttachment.objects.get_or_create(
            message=message,
            document=document,
            defaults={"attached_by": request.user},
        )
        if created:
            DocumentAuditLog.objects.create(
                document=document,
                actor=request.user,
                action="attached_to_message",
                ip_address=request.META.get("REMOTE_ADDR"),
            )
        return Response({
            "document_id": str(document.public_id),
            "message_id": str(message.public_id),
            "created": created,
            "detail": "فایل به پیام پیوست شد." if created else "این فایل قبلاً به پیام پیوست شده است.",
        }, status=201 if created else 200)

    @transaction.atomic
    def delete(self, request, public_id, document_public_id):
        message = self.get_message(request, public_id)
        attachment = MessageAttachment.objects.filter(
            message=message,
            document__public_id=document_public_id,
        ).select_related("document").first()
        if not attachment:
            raise NotFound("پیوست پیدا نشد.")
        document = attachment.document
        attachment.delete()
        DocumentAuditLog.objects.create(
            document=document,
            actor=request.user,
            action="detached_from_message",
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        return Response({"removed": True})


class MessageAttachmentDownloadView(APIView):
    """دانلود سند پیوست‌شده فقط برای اعضای فعال همان گفتگو."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id, document_public_id):
        attachment = MessageAttachment.objects.filter(
            message__public_id=public_id,
            message__deleted_at__isnull=True,
            message__conversation__participants__user=request.user,
            message__conversation__participants__is_active=True,
            document__public_id=document_public_id,
            document__is_active=True,
        ).select_related("document", "message", "message__conversation").first()
        if not attachment or not user_can_access_conversation(request.user, attachment.message.conversation):
            raise NotFound("پیوست پیدا نشد.")
        document = attachment.document
        if not document.file:
            raise NotFound("فایل سند در دسترس نیست.")
        try:
            stream = document.file.open("rb")
        except (FileNotFoundError, OSError):
            raise NotFound("فایل سند در دسترس نیست.")

        DocumentAuditLog.objects.create(
            document=document,
            actor=request.user,
            action="downloaded_from_message",
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        filename = document.file.name.rsplit("/", 1)[-1]
        response = FileResponse(stream, as_attachment=True, filename=filename)
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class ConversationNotificationSettingsView(APIView):
    """تنظیم بی‌صدا کردن اعلان‌ها برای هر گفتگو و هر کاربر."""
    permission_classes = [permissions.IsAuthenticated]

    def get_participant(self, request, public_id, lock=False):
        queryset = Participant.objects
        if lock:
            queryset = queryset.select_for_update()
        participant = queryset.filter(
            conversation__public_id=public_id,
            user=request.user,
            is_active=True,
        ).select_related("conversation").first()
        if not participant or not user_can_access_conversation(request.user, participant.conversation):
            raise NotFound("گفتگو پیدا نشد.")
        return participant

    def get(self, request, public_id):
        participant = self.get_participant(request, public_id)
        muted = participant.is_muted and (
            participant.muted_until is None or participant.muted_until > timezone.now()
        )
        return Response({
            "muted": muted,
            "muted_until": participant.muted_until if muted else None,
        })

    @transaction.atomic
    def patch(self, request, public_id):
        participant = self.get_participant(request, public_id, lock=True)
        muted = request.data.get("muted")
        if not isinstance(muted, bool):
            raise ValidationError({"muted": "مقدار muted باید درست یا نادرست باشد."})

        if not muted:
            participant.is_muted = False
            participant.muted_until = None
        else:
            raw_until = request.data.get("muted_until")
            if raw_until is None:
                participant.is_muted = True
                participant.muted_until = None
            else:
                if not isinstance(raw_until, str):
                    raise ValidationError({"muted_until": "تاریخ انقضا باید متن معتبر باشد."})
                muted_until = parse_datetime(raw_until)
                if not muted_until or timezone.is_naive(muted_until):
                    raise ValidationError({"muted_until": "تاریخ باید معتبر و همراه منطقه زمانی باشد."})
                if muted_until <= timezone.now():
                    raise ValidationError({"muted_until": "تاریخ انقضا باید در آینده باشد."})
                participant.is_muted = True
                participant.muted_until = muted_until

        participant.save(update_fields=["is_muted", "muted_until"])
        return Response({
            "muted": participant.is_muted,
            "muted_until": participant.muted_until,
        })


class ConversationPresenceView(APIView):
    """نمایش اعضای آنلاین و در حال نوشتن بدون افشای وضعیت کاربران غیرفعال."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        conversation = Conversation.objects.filter(public_id=public_id).first()
        if not conversation or not user_can_access_conversation(request.user, conversation):
            raise NotFound("گفتگو پیدا نشد.")

        now = timezone.now()
        participants = Participant.objects.filter(
            conversation__public_id=public_id,
            is_active=True,
        ).filter(
            Q(last_active_at__gt=now - timedelta(seconds=90))
            | Q(typing_until__gt=now)
        ).select_related("user").order_by("-last_active_at")[:100]

        online_users = []
        typing_users = []
        for participant in participants:
            user_data = {
                "user_id": str(participant.user.public_id),
                "display_name": participant.user.display_name or participant.user.username,
            }
            if participant.last_active_at and participant.last_active_at > now - timedelta(seconds=90):
                online_users.append({
                    **user_data,
                    "last_active_at": participant.last_active_at,
                })
            if participant.typing_until and participant.typing_until > now:
                typing_users.append(user_data)

        return Response({
            "online_users": online_users,
            "typing_users": typing_users,
            "online_timeout_seconds": 90,
            "typing_timeout_seconds": 5,
        })


class ConversationPresenceHeartbeatView(APIView):
    """ثبت heartbeat با محدودیت نوشتن هر ۳۰ ثانیه برای هر عضویت."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        conversation = Conversation.objects.filter(public_id=public_id).first()
        if not conversation or not user_can_access_conversation(request.user, conversation):
            raise NotFound("گفتگو پیدا نشد.")
        participant = Participant.objects.select_for_update().filter(
            conversation=conversation,
            user=request.user,
            is_active=True,
        ).first()
        if not participant:
            raise NotFound("گفتگو پیدا نشد.")

        now = timezone.now()
        if participant.last_active_at is None or participant.last_active_at <= now - timedelta(seconds=30):
            participant.last_active_at = now
            participant.save(update_fields=["last_active_at"])
        return Response({
            "online": True,
            "last_active_at": participant.last_active_at,
            "next_heartbeat_after_seconds": 30,
        })


class ConversationTypingView(APIView):
    """وضعیت نوشتن با انقضای پنج‌ثانیه‌ای."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        is_typing = request.data.get("is_typing")
        if not isinstance(is_typing, bool):
            raise ValidationError({"is_typing": "مقدار is_typing باید درست یا نادرست باشد."})

        conversation = Conversation.objects.filter(public_id=public_id).first()
        if not conversation or not user_can_access_conversation(request.user, conversation):
            raise NotFound("گفتگو پیدا نشد.")
        participant = Participant.objects.filter(
            conversation=conversation,
            user=request.user,
            is_active=True,
        ).first()
        if not participant:
            raise NotFound("گفتگو پیدا نشد.")

        now = timezone.now()
        participant.typing_until = now + timedelta(seconds=5) if is_typing else None
        if is_typing:
            participant.last_active_at = now
            participant.save(update_fields=["typing_until", "last_active_at"])
        else:
            participant.save(update_fields=["typing_until"])
        return Response({
            "is_typing": is_typing,
            "expires_in_seconds": 5 if is_typing else 0,
        })


class CommunityGroupSettingsView(APIView):
    """ویرایش تنظیمات اصلی گروه توسط مدیر اصلی."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def patch(self, request, public_id):
        group = CommunityGroup.objects.select_for_update().filter(
            conversation__public_id=public_id,
            is_active=True,
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")

        actor = Participant.objects.filter(
            conversation=group.conversation,
            user=request.user,
            is_active=True,
        ).first()
        if not actor:
            raise NotFound("گروه پیدا نشد.")
        if actor.role != Participant.Role.ADMIN or group.created_by_id != request.user.id:
            raise PermissionDenied("فقط مدیر اصلی گروه می‌تواند تنظیمات آن را تغییر دهد.")

        allowed_fields = {"title", "description", "group_type", "city", "is_private"}
        unknown_fields = set(request.data.keys()) - allowed_fields
        if unknown_fields:
            raise ValidationError({"fields": "فیلد ارسال‌شده پشتیبانی نمی‌شود."})

        changed_group_fields = []
        if "title" in request.data:
            title = request.data["title"]
            if not isinstance(title, str) or not 3 <= len(title.strip()) <= 160:
                raise ValidationError({"title": "عنوان باید بین ۳ تا ۱۶۰ نویسه باشد."})
            group.conversation.title = title.strip()
            group.conversation.save(update_fields=["title", "updated_at"])

        if "description" in request.data:
            description = request.data["description"]
            if not isinstance(description, str) or len(description) > 2000:
                raise ValidationError({"description": "توضیحات باید متن و حداکثر ۲۰۰۰ نویسه باشد."})
            group.description = description.strip()
            changed_group_fields.append("description")

        if "group_type" in request.data:
            group_type = request.data["group_type"]
            allowed_types = {choice[0] for choice in CommunityGroup.GroupType.choices}
            if group_type not in allowed_types:
                raise ValidationError({"group_type": "نوع گروه معتبر نیست."})
            group.group_type = group_type
            changed_group_fields.append("group_type")

        if "city" in request.data:
            city = request.data["city"]
            if not isinstance(city, str) or len(city.strip()) > 100:
                raise ValidationError({"city": "نام شهر باید متن و حداکثر ۱۰۰ نویسه باشد."})
            group.city = city.strip()
            changed_group_fields.append("city")

        if "is_private" in request.data:
            is_private = request.data["is_private"]
            if not isinstance(is_private, bool):
                raise ValidationError({"is_private": "مقدار خصوصی بودن گروه باید درست یا نادرست باشد."})
            group.is_private = is_private
            changed_group_fields.append("is_private")

        if changed_group_fields:
            group.save(update_fields=changed_group_fields)

        return Response({
            "public_id": str(group.conversation.public_id),
            "title": group.conversation.title,
            "description": group.description,
            "group_type": group.group_type,
            "city": group.city or None,
            "is_private": group.is_private,
        })


class MessagePinView(APIView):
    """سنجاق یا برداشتن سنجاق پیام با کنترل دسترسی گفتگو."""
    permission_classes = [permissions.IsAuthenticated]

    def get_message_and_conversation(self, request, public_id):
        message = Message.objects.select_for_update().select_related("conversation").filter(
            public_id=public_id,
            deleted_at__isnull=True,
        ).first()
        if not message:
            raise NotFound("پیام پیدا نشد.")
        participant = Participant.objects.filter(
            conversation=message.conversation,
            user=request.user,
            is_active=True,
        ).first()
        if not participant or not user_can_access_conversation(request.user, message.conversation):
            raise NotFound("پیام پیدا نشد.")

        group = CommunityGroup.objects.filter(conversation=message.conversation).first()
        if group and participant.role not in [Participant.Role.ADMIN, Participant.Role.MODERATOR]:
            raise PermissionDenied("در گروه عمومی فقط مدیر یا ناظر می‌تواند پیام را سنجاق کند.")
        return message, message.conversation

    @transaction.atomic
    def post(self, request, public_id):
        message, conversation = self.get_message_and_conversation(request, public_id)
        Conversation.objects.select_for_update().get(pk=conversation.pk)
        pin, created = MessagePin.objects.get_or_create(
            message=message,
            defaults={"pinned_by": request.user},
        )
        if created:
            pin_count = MessagePin.objects.filter(
                message__conversation=conversation,
                message__deleted_at__isnull=True,
            ).count()
            if pin_count > 10:
                raise ValidationError("هر گفتگو حداکثر می‌تواند ۱۰ پیام سنجاق‌شده داشته باشد.")
        return Response({
            "pinned": True,
            "created": created,
            "message_id": str(message.public_id),
            "pinned_at": pin.pinned_at,
        }, status=201 if created else 200)

    @transaction.atomic
    def delete(self, request, public_id):
        message, _ = self.get_message_and_conversation(request, public_id)
        deleted, _ = MessagePin.objects.filter(message=message).delete()
        return Response({"pinned": False, "removed": bool(deleted)})


class ConversationPinnedMessagesView(APIView):
    """فهرست پیام‌های سنجاق‌شده برای اعضای فعال گفتگو."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        conversation = Conversation.objects.filter(public_id=public_id).first()
        if not conversation or not user_can_access_conversation(request.user, conversation):
            raise NotFound("گفتگو پیدا نشد.")

        pins = MessagePin.objects.filter(
            message__conversation=conversation,
            message__deleted_at__isnull=True,
        ).select_related(
            "message", "message__sender", "message__reply_to",
            "message__reply_to__sender", "pinned_by",
        ).prefetch_related(
            "message__reactions", "message__attachments__document"
        )[:10]
        return Response([{
            "pinned_at": pin.pinned_at,
            "pinned_by": {
                "user_id": str(pin.pinned_by.public_id),
                "display_name": pin.pinned_by.display_name or pin.pinned_by.username,
            },
            "message": MessageSerializer(
                pin.message,
                context={"request": request},
            ).data,
        } for pin in pins])


class MessageSearchView(generics.ListAPIView):
    """جست‌وجوی متن پیام فقط در گفتگوی قابل‌دسترسی کاربر."""
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        conversation = Conversation.objects.filter(
            public_id=self.kwargs["public_id"],
            participants__user=self.request.user,
            participants__is_active=True,
        ).distinct().first()
        if not conversation or not user_can_access_conversation(self.request.user, conversation):
            raise NotFound("گفتگو پیدا نشد.")

        query = self.request.query_params.get("q", "")
        if not isinstance(query, str):
            raise ValidationError({"q": "عبارت جست‌وجو معتبر نیست."})
        query = query.strip()
        if len(query) < 2 or len(query) > 100:
            raise ValidationError({"q": "عبارت جست‌وجو باید بین ۲ تا ۱۰۰ نویسه باشد."})

        return Message.objects.filter(
            conversation=conversation,
            deleted_at__isnull=True,
            body__icontains=query,
        ).select_related(
            "sender", "reply_to", "reply_to__sender"
        ).prefetch_related(
            "reactions", "attachments__document"
        ).order_by("-created_at", "-pk")


class MessageReadReceiptsView(APIView):
    """نمایش اعضایی که پیام مشخص را خوانده‌اند؛ فقط برای اعضای همان گفتگو."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        message = Message.objects.filter(
            public_id=public_id,
            deleted_at__isnull=True,
        ).select_related("conversation").first()
        if not message:
            raise NotFound("پیام پیدا نشد.")

        is_member = user_can_access_conversation(request.user, message.conversation)
        if not is_member:
            raise NotFound("پیام پیدا نشد.")

        readers = Participant.objects.filter(
            conversation=message.conversation,
            is_active=True,
            last_read_at__gte=message.created_at,
        ).exclude(user_id=message.sender_id).select_related("user").order_by("last_read_at")
        data = [
            {
                "user_id": str(item.user.public_id),
                "display_name": item.user.display_name or item.user.username,
                "read_at": item.last_read_at,
            }
            for item in readers
        ]
        return Response({
            "message_id": str(message.public_id),
            "read_count": len(data),
            "read_by": data,
        })


class CommunityGroupArchiveView(APIView):
    """بایگانی گروه بدون حذف گفتگو یا تاریخچه پیام‌ها."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        group = CommunityGroup.objects.select_for_update().filter(
            conversation__public_id=public_id,
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        actor = Participant.objects.filter(
            conversation=group.conversation,
            user=request.user,
            is_active=True,
            role=Participant.Role.ADMIN,
        ).first()
        if not actor:
            raise NotFound("گروه پیدا نشد.")
        if group.created_by_id != request.user.id:
            raise PermissionDenied("فقط مدیر اصلی گروه می‌تواند آن را بایگانی کند.")
        if group.is_active:
            group.is_active = False
            group.save(update_fields=["is_active"])
        return Response({
            "archived": True,
            "group_id": str(group.conversation.public_id),
            "detail": "گروه بایگانی شد؛ تاریخچه گفتگو حفظ شده است.",
        })


class CommunityGroupRestoreView(APIView):
    """بازگردانی گروه بایگانی‌شده توسط مدیر اصلی."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        group = CommunityGroup.objects.select_for_update().filter(
            conversation__public_id=public_id,
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        actor = Participant.objects.filter(
            conversation=group.conversation,
            user=request.user,
            is_active=True,
            role=Participant.Role.ADMIN,
        ).first()
        if not actor:
            raise NotFound("گروه پیدا نشد.")
        if group.created_by_id != request.user.id:
            raise PermissionDenied("فقط مدیر اصلی گروه می‌تواند آن را بازگردانی کند.")
        if not group.is_active:
            group.is_active = True
            group.save(update_fields=["is_active"])
        return Response({
            "archived": False,
            "group_id": str(group.conversation.public_id),
            "detail": "گروه دوباره فعال شد.",
        })


class CommunityGroupMembersView(generics.ListAPIView):
    """فهرست صفحه‌بندی‌شده اعضای فعال برای اعضای همان گروه."""
    serializer_class = CommunityGroupMemberSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        group = CommunityGroup.objects.filter(
            conversation__public_id=self.kwargs["public_id"],
            is_active=True,
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه فعال پیدا نشد.")

        is_member = Participant.objects.filter(
            conversation=group.conversation,
            user=self.request.user,
            is_active=True,
        ).exists()
        if not is_member:
            raise NotFound("گروه پیدا نشد.")

        return Participant.objects.filter(
            conversation=group.conversation,
            is_active=True,
        ).select_related("user").order_by("joined_at", "pk")


class MessageEditHistoryView(APIView):
    """نمایش تاریخچه ویرایش پیام فقط برای اعضای فعال گفتگوی مربوطه."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        message = Message.objects.select_related("conversation").filter(
            public_id=public_id,
            deleted_at__isnull=True,
        ).first()
        if not message or not user_can_access_conversation(request.user, message.conversation):
            raise NotFound("پیام پیدا نشد.")
        history = MessageEdit.objects.filter(
            message=message,
        ).select_related("editor").order_by("-edited_at", "-pk")
        return Response([
            {
                "editor_id": str(item.editor.public_id),
                "editor_name": item.editor.display_name or item.editor.username,
                "previous_body": item.previous_body,
                "edited_at": item.edited_at,
            }
            for item in history
        ])
