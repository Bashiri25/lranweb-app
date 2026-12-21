from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q, Max, Exists, OuterRef, Count
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import NotFound, ValidationError, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Conversation, Participant, Message, CommunityGroup, CommunityGroupManager, CommunityGroupJoinRequest, CommunityGroupBan, CommunityGroupModerationLog, MessageEdit
from apps.teams.models import Team, TeamMembership
from .serializers import ConversationSerializer, MessageSerializer
from apps.notifications.models import Notification
from apps.notifications.services import create_user_notification

User = get_user_model()

def _has_current_conversation_access(conversation, user):
    """Check participant status and current team membership for team chats."""
    if not Participant.objects.filter(
        conversation=conversation, user=user, is_active=True
    ).exists():
        return False
    if conversation.conversation_type == Conversation.ConversationType.TEAM:
        team = Team.objects.filter(public_id=conversation.context_public_id).first()
        if team is None:
            return False
        return team.owner_id == user.id or TeamMembership.objects.filter(
            team=team, user=user
        ).exists()
    return True


class ConversationListCreateView(generics.ListCreateAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        from apps.teams.models import Team, TeamMembership

        user = self.request.user
        team_owner = Team.objects.filter(
            public_id=OuterRef("context_public_id"), owner=user
        )
        team_member = TeamMembership.objects.filter(
            team__public_id=OuterRef("context_public_id"), user=user
        )
        return (
            Conversation.objects.filter(
                participants__user=user, participants__is_active=True
            )
            .annotate(
                _is_current_team_owner=Exists(team_owner),
                _is_current_team_member=Exists(team_member),
            )
            .filter(
                ~Q(conversation_type=Conversation.ConversationType.TEAM)
                | Q(_is_current_team_owner=True)
                | Q(_is_current_team_member=True)
            )
            .distinct()
            .prefetch_related("participants__user")
        )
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

    def get_participant(self):
        try:
            participant = Participant.objects.select_related("conversation").get(
                conversation__public_id=self.kwargs["public_id"],
                user=self.request.user,
                is_active=True,
            )
        except Participant.DoesNotExist:
            raise NotFound("گفتگو پیدا نشد.")
        if not _has_current_conversation_access(participant.conversation, self.request.user):
            raise NotFound("گفتگو پیدا نشد.")
        return participant

    def get_conversation(self):
        return self.get_participant().conversation

    def get_queryset(self):
        participant = self.get_participant()
        messages = Message.objects.filter(
            conversation=participant.conversation,
            deleted_at__isnull=True,
        )
        if not participant.can_view_history:
            messages = messages.filter(created_at__gte=participant.joined_at)
        return messages.select_related("sender")

    @transaction.atomic
    def perform_create(self, serializer):
        participant = self.get_participant()
        conversation = participant.conversation
        body = serializer.validated_data["body"].strip()
        if not body:
            raise ValidationError({"body": "متن پیام نمی‌تواند خالی باشد."})
        serializer.save(conversation=conversation, sender=self.request.user)
        conversation.updated_at = timezone.now()
        conversation.save(update_fields=["updated_at"])

        recipients = Participant.objects.filter(
            conversation=conversation, is_active=True
        ).exclude(user=self.request.user).select_related("user")
        if conversation.conversation_type == Conversation.ConversationType.TEAM:
            team = Team.objects.filter(public_id=conversation.context_public_id).first()
            if team is None:
                recipients = recipients.none()
            else:
                active_member_ids = TeamMembership.objects.filter(
                    team=team
                ).values_list("user_id", flat=True)
                recipients = recipients.filter(
                    Q(user_id=team.owner_id) | Q(user_id__in=active_member_ids)
                )

        conversation_title = conversation.title.strip() or "گفتگوی خصوصی"
        for recipient in recipients:
            create_user_notification(
                recipient=recipient.user,
                actor=self.request.user,
                notification_type=Notification.Type.MESSAGE,
                title="پیام جدید",
                body=f"در «{conversation_title[:100]}» پیام جدیدی دریافت کردید.",
                target_type="conversation",
                target_id=conversation.public_id,
            )

class MessageDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        message = Message.objects.select_for_update().select_related("conversation").filter(
            public_id=public_id, deleted_at__isnull=True
        ).first()
        if message is None:
            raise NotFound("پیام پیدا نشد.")
        participant = Participant.objects.filter(
            conversation=message.conversation, user=request.user, is_active=True
        ).first()
        if (
            participant is None
            or message.created_at < participant.joined_at
            or not _has_current_conversation_access(message.conversation, request.user)
        ):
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
    def delete(self, request, public_id):
        try: message = Message.objects.select_related("conversation").get(public_id=public_id, deleted_at__isnull=True)
        except Message.DoesNotExist: raise NotFound("پیام پیدا نشد.")
        participant = Participant.objects.filter(
            conversation=message.conversation, user=request.user, is_active=True
        ).first()
        if (
            participant is None
            or message.created_at < participant.joined_at
            or not _has_current_conversation_access(message.conversation, request.user)
        ):
            raise NotFound("پیام پیدا نشد.")
        if message.sender_id != request.user.id: raise PermissionDenied("فقط فرستنده می‌تواند پیام را حذف کند.")
        message.deleted_at = timezone.now()
        message.save(update_fields=["deleted_at"])
        return Response(status=204)

class MessageEditHistoryView(APIView):
    """تاریخچه ویرایش پیام فقط برای اعضای مجاز و دارای دسترسی به همان پیام."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        message = Message.objects.select_related("conversation").filter(
            public_id=public_id, deleted_at__isnull=True
        ).first()
        if message is None:
            raise NotFound("پیام پیدا نشد.")
        participant = Participant.objects.filter(
            conversation=message.conversation, user=request.user, is_active=True
        ).first()
        if (
            participant is None
            or not _has_current_conversation_access(message.conversation, request.user)
            or (
                not participant.can_view_history
                and message.created_at < participant.joined_at
            )
        ):
            raise NotFound("پیام پیدا نشد.")
        history = MessageEdit.objects.filter(
            message=message
        ).select_related("editor").order_by("-edited_at", "-pk")
        return Response([{
            "editor_id": str(item.editor.public_id),
            "editor_name": item.editor.display_name or item.editor.username,
            "previous_body": item.previous_body,
            "edited_at": item.edited_at,
        } for item in history])


class ConversationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try:
            participant = Participant.objects.select_related("conversation").get(
                conversation__public_id=public_id, user=request.user, is_active=True
            )
        except Participant.DoesNotExist:
            raise NotFound("گفتگو پیدا نشد.")
        if not _has_current_conversation_access(participant.conversation, request.user):
            raise NotFound("گفتگو پیدا نشد.")
        participant.last_read_at = timezone.now()
        participant.save(update_fields=["last_read_at"])
        return Response({
            "detail": "گفتگو خوانده‌شده علامت خورد.",
            "unread_count": 0,
            "last_read_at": participant.last_read_at,
        })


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
                defaults={
                    "is_active": True,
                    "can_view_history": group.show_previous_messages_to_new_members,
                }
            )
            if not participant.is_active:
                participant.is_active = True
                participant.joined_at = timezone.now()
                participant.last_read_at = None
                participant.can_view_history = group.show_previous_messages_to_new_members
                participant.save(update_fields=[
                    "is_active", "joined_at", "last_read_at", "can_view_history"
                ])
                created = True
            if created:
                joined += 1
        return Response({"joined": joined, "city": city,
                         "detail": "گپ‌های فعال شهر با عضویت شما هماهنگ شدند."})


class CommunityGroupListView(APIView):
    """فهرست گروه‌های عمومی فعال را بدون نمایش اطلاعات اعضا ارائه می‌کند."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        groups = list(
            CommunityGroup.objects.filter(is_active=True)
            .select_related("conversation")
            .annotate(
                active_member_count=Count(
                    "conversation__participants",
                    filter=Q(conversation__participants__is_active=True),
                    distinct=True,
                )
            )
            .order_by("group_type", "city")
        )
        group_ids = [group.id for group in groups]
        conversation_ids = [group.conversation_id for group in groups]
        memberships = {
            item.conversation_id: item.is_active
            for item in Participant.objects.filter(
                conversation_id__in=conversation_ids, user=request.user
            )
        }
        pending_group_ids = set(
            CommunityGroupJoinRequest.objects.filter(
                group_id__in=group_ids,
                user=request.user,
                status=CommunityGroupJoinRequest.Status.PENDING,
            ).values_list("group_id", flat=True)
        )
        managed_group_ids = set(
            CommunityGroupManager.objects.filter(
                group_id__in=group_ids,
                user=request.user,
                group__conversation__participants__user=request.user,
                group__conversation__participants__is_active=True,
            ).values_list("group_id", flat=True)
        )
        results = []
        for group in groups:
            if memberships.get(group.conversation_id, False):
                membership_status = "member"
            elif group.id in pending_group_ids:
                membership_status = "pending"
            else:
                membership_status = "not_member"
            results.append({
                "public_id": str(group.conversation.public_id),
                "my_membership_status": membership_status,
                "title": group.conversation.title,
                "group_type": group.group_type,
                "group_type_label": group.get_group_type_display(),
                "city": group.city or None,
                "description": group.description,
                "member_count": group.active_member_count,
                "show_previous_messages_to_new_members": group.show_previous_messages_to_new_members,
                "requires_approval": group.requires_approval,
                "can_manage": group.created_by_id == request.user.id or group.id in managed_group_ids,
                "is_owner": group.created_by_id == request.user.id,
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
            "show_previous_messages_to_new_members": group.show_previous_messages_to_new_members,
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
        if CommunityGroupBan.objects.filter(
            group=group, user=request.user, revoked_at__isnull=True
        ).exists():
            raise NotFound("گروه پیدا نشد.")
        participant = Participant.objects.filter(
            conversation=group.conversation, user=request.user
        ).first()
        if participant and participant.is_active:
            return Response({
                "joined": True, "already_member": True,
                "group_id": str(group.conversation.public_id),
            }, status=200)

        if group.requires_approval:
            join_request, created = CommunityGroupJoinRequest.objects.get_or_create(
                group=group,
                user=request.user,
                status=CommunityGroupJoinRequest.Status.PENDING,
                defaults={"message": str(request.data.get("message", "")).strip()[:500]},
            )
            if created:
                manager_ids = set(
                    CommunityGroupManager.objects.filter(
                        group=group,
                        user__is_active=True,
                        user__private_conversations__conversation=group.conversation,
                        user__private_conversations__is_active=True,
                    ).values_list("user_id", flat=True)
                )
                recipients = User.objects.filter(
                    Q(id=group.created_by_id) | Q(id__in=manager_ids),
                    is_active=True,
                ).distinct()
                for recipient in recipients:
                    if recipient.id == request.user.id:
                        continue
                    create_user_notification(
                        recipient=recipient,
                        actor=request.user,
                        notification_type=Notification.Type.SYSTEM,
                        title="درخواست عضویت جدید",
                        body=f"برای گروه «{group.conversation.title[:100]}» درخواست عضویت ثبت شده است.",
                        target_type="group_join_request",
                        target_id=str(join_request.public_id),
                    )
            return Response({
                "joined": False,
                "request_pending": True,
                "request_id": str(join_request.public_id),
                "detail": "درخواست عضویت برای مدیران ارسال شد.",
            }, status=202)

        if participant is None:
            Participant.objects.create(
                conversation=group.conversation,
                user=request.user,
                is_active=True,
                can_view_history=group.show_previous_messages_to_new_members,
            )
        else:
            participant.is_active = True
            participant.joined_at = timezone.now()
            participant.last_read_at = None
            participant.can_view_history = group.show_previous_messages_to_new_members
            participant.save(update_fields=[
                "is_active", "joined_at", "last_read_at", "can_view_history"
            ])
        return Response({
            "joined": True, "already_member": False,
            "group_id": str(group.conversation.public_id),
        }, status=200)


class CommunityGroupJoinRequestsView(APIView):
    """مدیران فعال، درخواست‌های عضویت گروه را بررسی می‌کنند."""
    permission_classes = [permissions.IsAuthenticated]

    def _managed_group(self, public_id, user):
        group = CommunityGroup.objects.filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if group is None or not (
            group.created_by_id == user.id or (
                CommunityGroupManager.objects.filter(group=group, user=user).exists()
                and Participant.objects.filter(
                    conversation=group.conversation, user=user, is_active=True
                ).exists()
            )
        ):
            raise NotFound("گروه پیدا نشد.")
        return group

    def get(self, request, public_id):
        group = self._managed_group(public_id, request.user)
        requests = CommunityGroupJoinRequest.objects.filter(
            group=group, status=CommunityGroupJoinRequest.Status.PENDING
        ).select_related("user").order_by("created_at")
        return Response([{
            "public_id": str(item.public_id),
            "user_public_id": str(item.user.public_id),
            "display_name": item.user.display_name or item.user.username,
            "message": item.message,
            "created_at": item.created_at,
        } for item in requests])

    @transaction.atomic
    def post(self, request, public_id, request_public_id):
        group = self._managed_group(public_id, request.user)
        action = request.data.get("action")
        if action not in ["approve", "reject"]:
            raise ValidationError({"action": "عملیات باید approve یا reject باشد."})
        join_request = CommunityGroupJoinRequest.objects.select_for_update().filter(
            public_id=request_public_id,
            group=group,
            status=CommunityGroupJoinRequest.Status.PENDING,
        ).select_related("user").first()
        if join_request is None:
            raise NotFound("درخواست در انتظار بررسی پیدا نشد.")
        if CommunityGroupBan.objects.filter(
            group=group, user=join_request.user, revoked_at__isnull=True
        ).exists():
            raise NotFound("درخواست در انتظار بررسی پیدا نشد.")
        now = timezone.now()
        join_request.status = (
            CommunityGroupJoinRequest.Status.APPROVED
            if action == "approve"
            else CommunityGroupJoinRequest.Status.REJECTED
        )
        join_request.reviewed_at = now
        join_request.reviewed_by = request.user
        join_request.save(update_fields=["status", "reviewed_at", "reviewed_by"])
        CommunityGroupModerationLog.objects.create(
            group=group, actor=request.user, target=join_request.user,
            action=(
                CommunityGroupModerationLog.Action.REQUEST_APPROVE
                if action == "approve"
                else CommunityGroupModerationLog.Action.REQUEST_REJECT
            ),
        )
        if action == "approve":
            participant, created = Participant.objects.get_or_create(
                conversation=group.conversation,
                user=join_request.user,
                defaults={
                    "is_active": True,
                    "can_view_history": group.show_previous_messages_to_new_members,
                },
            )
            if not created and not participant.is_active:
                participant.is_active = True
                participant.joined_at = now
                participant.last_read_at = None
                participant.can_view_history = group.show_previous_messages_to_new_members
                participant.save(update_fields=[
                    "is_active", "joined_at", "last_read_at", "can_view_history"
                ])
        create_user_notification(
            recipient=join_request.user,
            actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="درخواست عضویت تأیید شد" if action == "approve" else "درخواست عضویت رد شد",
            body=f"درخواست شما برای گروه «{group.conversation.title[:100]}» بررسی شد.",
            target_type="community_group",
            target_id=str(group.conversation.public_id),
        )
        return Response({
            "status": join_request.status,
            "detail": "عضویت تأیید شد." if action == "approve" else "درخواست عضویت رد شد.",
        })


class CommunityGroupMembersView(APIView):
    """فهرست اعضا و کاربران مسدودشده فقط برای مالک یا مدیر فعال."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id):
        group = CommunityGroup.objects.filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if group is None or not (
            group.created_by_id == request.user.id or (
                CommunityGroupManager.objects.filter(group=group, user=request.user).exists()
                and Participant.objects.filter(
                    conversation=group.conversation, user=request.user, is_active=True
                ).exists()
            )
        ):
            raise NotFound("گروه پیدا نشد.")
        manager_ids = set(
            CommunityGroupManager.objects.filter(group=group).values_list("user_id", flat=True)
        )
        banned_ids = set(CommunityGroupBan.objects.filter(
            group=group, revoked_at__isnull=True
        ).values_list("user_id", flat=True))
        participants = list(Participant.objects.filter(
            conversation=group.conversation, is_active=True
        ).select_related("user").order_by("joined_at"))
        results = [{
            "user_public_id": str(item.user.public_id),
            "display_name": item.user.display_name or item.user.username,
            "is_owner": item.user_id == group.created_by_id,
            "is_manager": item.user_id in manager_ids,
            "is_active": True,
            "is_banned": item.user_id in banned_ids,
            "can_moderate": (
                item.user_id != request.user.id
                and item.user_id != group.created_by_id
                and (group.created_by_id == request.user.id or item.user_id not in manager_ids)
            ),
        } for item in participants]
        active_ids = {item.user_id for item in participants}
        banned_users = User.objects.filter(
            id__in=banned_ids - active_ids, is_active=True
        )
        results.extend([{
            "user_public_id": str(user.public_id),
            "display_name": user.display_name or user.username,
            "is_owner": False,
            "is_manager": False,
            "is_active": False,
            "is_banned": True,
            "can_moderate": user.id != request.user.id,
        } for user in banned_users])
        return Response(results)


class CommunityGroupModerationView(APIView):
    """مالک و مدیران فعال می‌توانند اعضای عادی را حذف یا مسدود کنند."""
    permission_classes = [permissions.IsAuthenticated]

    def _managed_group(self, public_id, user):
        group = CommunityGroup.objects.filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if group is None or not (
            group.created_by_id == user.id or (
                CommunityGroupManager.objects.filter(group=group, user=user).exists()
                and Participant.objects.filter(
                    conversation=group.conversation, user=user, is_active=True
                ).exists()
            )
        ):
            raise NotFound("گروه پیدا نشد.")
        return group

    def get(self, request, public_id):
        group = self._managed_group(public_id, request.user)
        logs = CommunityGroupModerationLog.objects.filter(
            group=group
        ).select_related("actor", "target")[:100]
        return Response([{
            "action": item.action,
            "action_label": item.get_action_display(),
            "actor_name": item.actor.display_name or item.actor.username,
            "target_name": item.target.display_name or item.target.username,
            "reason": item.reason,
            "created_at": item.created_at,
        } for item in logs])

    @transaction.atomic
    def post(self, request, public_id):
        group = self._managed_group(public_id, request.user)
        target_public_id = request.data.get("user_public_id")
        action = request.data.get("action")
        reason = str(request.data.get("reason", "")).strip()[:500]
        if action not in ["remove", "ban", "unban"]:
            raise ValidationError({"action": "عملیات معتبر نیست."})
        target = User.objects.filter(public_id=target_public_id, is_active=True).first()
        if target is None or target.id == group.created_by_id or target.id == request.user.id:
            raise NotFound("عضو موردنظر پیدا نشد.")
        target_is_manager = CommunityGroupManager.objects.filter(group=group, user=target).exists()
        actor_is_owner = group.created_by_id == request.user.id
        if target_is_manager and not actor_is_owner:
            raise NotFound("عضو موردنظر پیدا نشد.")

        participant = Participant.objects.filter(
            conversation=group.conversation, user=target
        ).first()
        active_ban = CommunityGroupBan.objects.filter(
            group=group, user=target, revoked_at__isnull=True
        ).first()

        if action == "remove":
            if participant is None or not participant.is_active:
                raise NotFound("عضو فعالی با این شناسه پیدا نشد.")
            participant.is_active = False
            participant.save(update_fields=["is_active"])
            if actor_is_owner and target_is_manager:
                CommunityGroupModerationLog.objects.create(
                    group=group, actor=request.user, target=target,
                    action=CommunityGroupModerationLog.Action.MANAGER_REMOVE,
                    reason="نقش مدیریتی همراه با حذف عضویت لغو شد.",
                )
                CommunityGroupManager.objects.filter(group=group, user=target).delete()
        elif action == "ban":
            if active_ban:
                raise ValidationError("این کاربر از قبل در گروه مسدود است.")
            pending_request = CommunityGroupJoinRequest.objects.filter(
                group=group, user=target, status=CommunityGroupJoinRequest.Status.PENDING
            ).exists()
            if not (participant and participant.is_active) and not pending_request:
                raise NotFound("عضو یا درخواست‌دهنده فعالی با این شناسه پیدا نشد.")
            CommunityGroupBan.objects.create(
                group=group, user=target, banned_by=request.user, reason=reason
            )
            if participant and participant.is_active:
                participant.is_active = False
                participant.save(update_fields=["is_active"])
            if actor_is_owner and target_is_manager:
                CommunityGroupModerationLog.objects.create(
                    group=group, actor=request.user, target=target,
                    action=CommunityGroupModerationLog.Action.MANAGER_REMOVE,
                    reason="نقش مدیریتی همراه با مسدودسازی لغو شد.",
                )
                CommunityGroupManager.objects.filter(group=group, user=target).delete()
            CommunityGroupJoinRequest.objects.filter(
                group=group, user=target, status=CommunityGroupJoinRequest.Status.PENDING
            ).update(
                status=CommunityGroupJoinRequest.Status.REJECTED,
                reviewed_at=timezone.now(), reviewed_by=request.user,
            )
        else:
            if active_ban is None:
                raise NotFound("مسدودسازی فعالی برای این کاربر وجود ندارد.")
            active_ban.revoked_at = timezone.now()
            active_ban.revoked_by = request.user
            active_ban.save(update_fields=["revoked_at", "revoked_by"])

        CommunityGroupModerationLog.objects.create(
            group=group, actor=request.user, target=target, action=action, reason=reason
        )
        create_user_notification(
            recipient=target, actor=request.user, notification_type=Notification.Type.SYSTEM,
            title="وضعیت عضویت گروه تغییر کرد",
            body=f"دسترسی شما به گروه «{group.conversation.title[:100]}» تغییر کرده است.",
            target_type="community_group", target_id=str(group.conversation.public_id),
        )
        return Response({"detail": "اقدام مدیریتی ثبت شد.", "action": action})


class CommunityGroupManagersView(APIView):
    """فقط مالک گروه می‌تواند مدیران کمکی را مشاهده یا تعیین کند."""
    permission_classes = [permissions.IsAuthenticated]

    def _owned_group(self, public_id, user):
        group = CommunityGroup.objects.filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if group is None or group.created_by_id != user.id:
            raise NotFound("گروه پیدا نشد.")
        return group

    def get(self, request, public_id):
        group = self._owned_group(public_id, request.user)
        managers = CommunityGroupManager.objects.filter(
            group=group
        ).select_related("user").order_by("created_at")
        return Response([{
            "user_public_id": str(item.user.public_id),
            "display_name": item.user.display_name or item.user.username,
            "assigned_at": item.created_at,
        } for item in managers])

    @transaction.atomic
    def post(self, request, public_id):
        group = self._owned_group(public_id, request.user)
        user_public_id = request.data.get("user_public_id")
        if not user_public_id:
            raise ValidationError({"user_public_id": "شناسه عمومی عضو الزامی است."})
        member = User.objects.filter(public_id=user_public_id, is_active=True).first()
        if member is None or member.id == group.created_by_id:
            raise NotFound("عضو فعالی با این شناسه در گروه پیدا نشد.")
        if not Participant.objects.filter(
            conversation=group.conversation, user=member, is_active=True
        ).exists():
            raise NotFound("عضو فعالی با این شناسه در گروه پیدا نشد.")
        manager, created = CommunityGroupManager.objects.get_or_create(
            group=group, user=member, defaults={"assigned_by": request.user}
        )
        if created:
            CommunityGroupModerationLog.objects.create(
                group=group, actor=request.user, target=member,
                action=CommunityGroupModerationLog.Action.MANAGER_ADD,
            )
        return Response({
            "user_public_id": str(member.public_id),
            "display_name": member.display_name or member.username,
            "created": created,
            "detail": "مدیر گروه تعیین شد." if created else "این عضو از قبل مدیر گروه است.",
        }, status=201 if created else 200)

    @transaction.atomic
    def delete(self, request, public_id, user_public_id):
        group = self._owned_group(public_id, request.user)
        manager = CommunityGroupManager.objects.filter(
            group=group, user__public_id=user_public_id
        ).first()
        if manager is None:
            raise NotFound("مدیر موردنظر پیدا نشد.")
        CommunityGroupModerationLog.objects.create(
            group=group, actor=request.user, target=manager.user,
            action=CommunityGroupModerationLog.Action.MANAGER_REMOVE,
        )
        manager.delete()
        return Response({"detail": "دسترسی مدیریتی عضو لغو شد."}, status=200)


class CommunityGroupHistorySettingsView(APIView):
    """فقط سازنده گروه می‌تواند سیاست نمایش تاریخچه به اعضای جدید را تغییر دهد."""
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, public_id):
        group = CommunityGroup.objects.filter(
            conversation__public_id=public_id,
            is_active=True,
        ).select_related("conversation").first()
        if group is None or not (
            group.created_by_id == request.user.id or (
                CommunityGroupManager.objects.filter(group=group, user=request.user).exists()
                and Participant.objects.filter(
                    conversation=group.conversation, user=request.user, is_active=True
                ).exists()
            )
        ):
            raise NotFound("گروه پیدا نشد.")

        updates = {}
        if "show_previous_messages_to_new_members" in request.data:
            value = request.data.get("show_previous_messages_to_new_members")
            if not isinstance(value, bool):
                raise ValidationError({
                    "show_previous_messages_to_new_members": "مقدار باید درست یا نادرست باشد."
                })
            updates["show_previous_messages_to_new_members"] = value
        if "requires_approval" in request.data:
            value = request.data.get("requires_approval")
            if not isinstance(value, bool):
                raise ValidationError({"requires_approval": "مقدار باید درست یا نادرست باشد."})
            updates["requires_approval"] = value
        if not updates:
            raise ValidationError("حداقل یک تنظیم معتبر ارسال کنید.")

        for field, value in updates.items():
            setattr(group, field, value)
        group.save(update_fields=list(updates))
        return Response({
            "group_id": str(group.conversation.public_id),
            "show_previous_messages_to_new_members": group.show_previous_messages_to_new_members,
            "requires_approval": group.requires_approval,
            "detail": "تنظیمات گروه ذخیره شد.",
        })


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
