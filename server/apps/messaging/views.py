from uuid import UUID
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q, Max
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.exceptions import NotFound, ValidationError, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Conversation, Participant, Message, CommunityGroup, CommunityGroupInvitation, CommunityGroupJoinRequest
from .serializers import ConversationSerializer, MessageSerializer

User = get_user_model()

def _get_visible_conversation_for_user(public_id, user):
    """گفتگوی غیرفعال یا گفتگوی بدون عضویت فعال را از دید کاربر پنهان می‌کند."""
    conversation = Conversation.objects.filter(public_id=public_id).first()
    if conversation is None:
        raise NotFound("گفتگو پیدا نشد.")
    if not Participant.objects.filter(
        conversation=conversation, user=user, is_active=True
    ).exists():
        raise NotFound("گفتگو پیدا نشد.")
    if (
        conversation.conversation_type == Conversation.ConversationType.GROUP
        and CommunityGroup.objects.filter(conversation=conversation, is_active=False).exists()
    ):
        raise NotFound("گفتگو پیدا نشد.")
    if conversation.conversation_type == Conversation.ConversationType.TEAM:
        from apps.teams.models import Team, TeamMembership
        team = Team.objects.filter(public_id=conversation.context_public_id).first()
        if team is None or (
            team.owner_id != user.id
            and not TeamMembership.objects.filter(team=team, user=user).exists()
        ):
            raise NotFound("گفتگو پیدا نشد.")
    return conversation


class UserSearchView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "user_search"

    """جست‌وجوی محدود کاربران برای انتخاب عضو در گفتگوها و گروه‌ها."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        query = str(request.query_params.get("q", "")).strip()
        if len(query) < 2:
            raise ValidationError({"q": "برای جست‌وجو حداقل دو نویسه وارد کن."})
        if len(query) > 80:
            raise ValidationError({"q": "عبارت جست‌وجو بیش از حد طولانی است."})

        users = User.objects.filter(is_active=True).exclude(pk=request.user.pk).filter(
            Q(username__icontains=query) | Q(display_name__icontains=query)
        ).only("public_id", "username", "display_name").order_by("display_name", "username")[:15]

        return Response([{
            "public_id": str(user.public_id),
            "username": user.username,
            "display_name": user.display_name or user.username,
        } for user in users])


class ConversationListCreateView(generics.ListCreateAPIView):
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        from apps.teams.models import Team
        allowed_team_ids = Team.objects.filter(
            Q(owner=self.request.user) | Q(memberships__user=self.request.user)
        ).values_list("public_id", flat=True)
        return Conversation.objects.filter(
            participants__user=self.request.user, participants__is_active=True
        ).filter(
            Q(community_group__isnull=True) | Q(community_group__is_active=True)
        ).filter(
            ~Q(conversation_type=Conversation.ConversationType.TEAM)
            | Q(context_public_id__in=allowed_team_ids)
        ).distinct().prefetch_related("participants__user")
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        ids = request.data.get("participant_ids", [])
        if not isinstance(ids, list) or not ids or len(ids) > 20:
            raise ValidationError({"participant_ids": "حداقل یک و حداکثر ۲۰ عضو دیگر مشخص کن."})
        if any(not isinstance(item, str) for item in ids):
            raise ValidationError({"participant_ids": "شناسه همه اعضا باید UUID متنی معتبر باشد."})
        if len(ids) != len(set(ids)):
            raise ValidationError({"participant_ids": "شناسه اعضا نباید تکراری باشد."})
        try:
            normalized_ids = [UUID(item) for item in ids]
        except (ValueError, TypeError, AttributeError):
            raise ValidationError({"participant_ids": "یکی از شناسه‌های اعضا معتبر نیست."})
        title = request.data.get("title", "")
        if not isinstance(title, str) or len(title) > 160:
            raise ValidationError({"title": "عنوان گفتگو باید متن و حداکثر ۱۶۰ نویسه باشد."})
        users = list(User.objects.filter(public_id__in=normalized_ids, is_active=True))
        if len(users) != len(normalized_ids) or request.user in users:
            raise ValidationError({"participant_ids": "شناسه اعضا نامعتبر، غیرفعال یا متعلق به خودت است."})
        conversation = Conversation.objects.create(created_by=request.user, title=title.strip())
        Participant.objects.create(conversation=conversation, user=request.user)
        Participant.objects.bulk_create([Participant(conversation=conversation, user=user) for user in users])
        return Response(ConversationSerializer(conversation, context={"request": request}).data, status=201)

class MessageListCreateView(generics.ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_conversation(self):
        return _get_visible_conversation_for_user(self.kwargs["public_id"], self.request.user)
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
        try:
            _get_visible_conversation_for_user(message.conversation.public_id, request.user)
        except NotFound:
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
        try:
            _get_visible_conversation_for_user(message.conversation.public_id, request.user)
        except NotFound:
            raise NotFound("پیام پیدا نشد.")
        if message.sender_id != request.user.id: raise PermissionDenied("فقط فرستنده می‌تواند پیام را حذف کند.")
        message.deleted_at = timezone.now()
        message.save(update_fields=["deleted_at"])
        return Response(status=204)

class ConversationReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        conversation = _get_visible_conversation_for_user(public_id, request.user)
        try: participant = Participant.objects.get(conversation=conversation, user=request.user, is_active=True)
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

        groups = CommunityGroup.objects.filter(
            is_active=True, city__iexact=city,
            join_policy=CommunityGroup.JoinPolicy.OPEN,
        ).select_related("conversation")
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
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        groups = CommunityGroup.objects.filter(
            is_active=True
        ).filter(
            Q(join_policy__in=[
                CommunityGroup.JoinPolicy.OPEN,
                CommunityGroup.JoinPolicy.APPROVAL,
            ]) | Q(
                conversation__participants__user=request.user,
                conversation__participants__is_active=True,
            )
        ).select_related("conversation").distinct().order_by("group_type", "city")
        results = []
        for group in groups:
            results.append({
                "public_id": str(group.conversation.public_id),
                "title": group.conversation.title,
                "group_type": group.group_type,
                "group_type_label": group.get_group_type_display(),
                "join_policy": group.join_policy,
                "city": group.city or None,
                "member_count": Participant.objects.filter(
                    conversation=group.conversation, is_active=True
                ).count(),
                "is_member": Participant.objects.filter(
                    conversation=group.conversation, user=request.user, is_active=True
                ).exists(),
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
        team = Team.objects.select_for_update().filter(public_id=team_id).first()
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
        Participant.objects.filter(conversation=conversation).exclude(
            user_id__in=allowed_ids
        ).update(is_active=False)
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
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_group_create"

    """کاربران می‌توانند گروه عمومی تازه بسازند."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        title = str(request.data.get("title", "")).strip()
        description = str(request.data.get("description", "")).strip()
        group_type = request.data.get("group_type", CommunityGroup.GroupType.TOPIC)
        city = str(request.data.get("city", "")).strip()
        join_policy = request.data.get("join_policy", CommunityGroup.JoinPolicy.APPROVAL)
        allowed_policies = {choice[0] for choice in CommunityGroup.JoinPolicy.choices}
        allowed_types = {choice[0] for choice in CommunityGroup.GroupType.choices}
        if len(title) < 3 or len(title) > 160:
            raise ValidationError({"title": "عنوان گروه باید بین ۳ تا ۱۶۰ نویسه باشد."})
        if group_type not in allowed_types:
            raise ValidationError({"group_type": "نوع گروه معتبر نیست."})
        if join_policy not in allowed_policies:
            raise ValidationError({"join_policy": "سیاست عضویت گروه معتبر نیست."})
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
            join_policy=join_policy,
        )
        return Response({
            "public_id": str(conversation.public_id),
            "title": conversation.title,
            "description": group.description,
            "group_type": group.group_type,
            "join_policy": group.join_policy,
            "city": group.city or None,
            "created_by": str(request.user.public_id),
            "detail": "گروه ساخته شد.",
        }, status=201)


class JoinCommunityGroupView(APIView):
    """عضویت مستقیم فقط در گروه‌های آزاد؛ سایر سیاست‌ها مسیر امن خود را دارند."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        group = CommunityGroup.objects.select_for_update().filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        if Participant.objects.filter(
            conversation=group.conversation, user=request.user, is_active=True
        ).exists():
            return Response({"joined": True, "already_member": True,
                             "group_id": str(group.conversation.public_id)})

        if group.join_policy == CommunityGroup.JoinPolicy.INVITE_ONLY:
            raise PermissionDenied("عضویت در این گروه فقط با دعوت مالک امکان‌پذیر است.")

        if group.join_policy == CommunityGroup.JoinPolicy.APPROVAL:
            join_request, created = CommunityGroupJoinRequest.objects.get_or_create(
                group=group, user=request.user,
                defaults={"message": str(request.data.get("message", "")).strip()[:500]},
            )
            if not created and join_request.status != CommunityGroupJoinRequest.Status.PENDING:
                join_request.status = CommunityGroupJoinRequest.Status.PENDING
                join_request.message = str(request.data.get("message", "")).strip()[:500]
                join_request.responded_by = None
                join_request.responded_at = None
                join_request.created_at = timezone.now()
                join_request.save(update_fields=[
                    "status", "message", "responded_by", "responded_at", "created_at"
                ])
            return Response({
                "joined": False,
                "request_id": str(join_request.public_id),
                "request_status": join_request.status,
                "detail": "درخواست عضویت برای بررسی مالک ثبت شد.",
            }, status=202 if created else 200)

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

        groups = CommunityGroup.objects.filter(is_active=True).filter(
            Q(join_policy__in=[
                CommunityGroup.JoinPolicy.OPEN,
                CommunityGroup.JoinPolicy.APPROVAL,
            ]) | Q(
                conversation__participants__user=user,
                conversation__participants__is_active=True,
            )
        ).select_related("conversation").distinct()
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


class CommunityGroupInvitationListCreateView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_group_invite"

    """مدیریت دعوت اعضا توسط مالک گروه و مشاهده دعوت‌های دریافتی."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, public_id=None):
        if public_id is not None:
            group = CommunityGroup.objects.filter(
                conversation__public_id=public_id, is_active=True
            ).select_related("conversation").first()
            if not group:
                raise NotFound("گروه پیدا نشد.")
            if group.created_by_id != request.user.id:
                raise PermissionDenied("فقط مالک گروه می‌تواند دعوت‌نامه‌های گروه را ببیند.")
            invitations = CommunityGroupInvitation.objects.filter(
                group=group
            ).select_related("invited_user", "invited_by")
            return Response([{
                "public_id": str(item.public_id),
                "user_id": str(item.invited_user.public_id),
                "display_name": item.invited_user.display_name or item.invited_user.username,
                "message": item.message,
                "status": item.status,
                "created_at": item.created_at,
                "responded_at": item.responded_at,
            } for item in invitations])

        invitations = CommunityGroupInvitation.objects.filter(
            invited_user=request.user
        ).select_related("group", "group__conversation", "invited_by")
        return Response([{
            "public_id": str(item.public_id),
            "group_id": str(item.group.conversation.public_id),
            "group_title": item.group.conversation.title,
            "invited_by": item.invited_by.display_name or item.invited_by.username,
            "message": item.message,
            "status": item.status,
            "created_at": item.created_at,
            "responded_at": item.responded_at,
        } for item in invitations])

    @transaction.atomic
    def post(self, request, public_id):
        group = CommunityGroup.objects.select_for_update().select_related("conversation").filter(
            conversation__public_id=public_id, is_active=True
        ).first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        if group.created_by_id != request.user.id:
            raise PermissionDenied("فقط مالک گروه می‌تواند اعضا را دعوت کند.")

        target_id = request.data.get("user_id")
        message = str(request.data.get("message", "")).strip()
        if len(message) > 500:
            raise ValidationError({"message": "متن دعوت حداکثر ۵۰۰ نویسه است."})
        try:
            target = User.objects.get(public_id=target_id, is_active=True)
        except (User.DoesNotExist, ValueError, TypeError):
            raise ValidationError({"user_id": "کاربر معتبر پیدا نشد."})
        if target.id == request.user.id:
            raise ValidationError({"user_id": "نمی‌توانی خودت را دعوت کنی."})
        if Participant.objects.filter(conversation=group.conversation, user=target, is_active=True).exists():
            raise ValidationError("این کاربر هم‌اکنون عضو گروه است.")

        invitation, created = CommunityGroupInvitation.objects.get_or_create(
            group=group, invited_user=target,
            defaults={"invited_by": request.user, "message": message},
        )
        if not created:
            if invitation.status == CommunityGroupInvitation.Status.PENDING:
                return Response({"public_id": str(invitation.public_id), "status": invitation.status}, status=200)
            invitation.invited_by = request.user
            invitation.message = message
            invitation.status = CommunityGroupInvitation.Status.PENDING
            invitation.created_at = timezone.now()
            invitation.responded_at = None
            invitation.save(update_fields=["invited_by", "message", "status", "created_at", "responded_at"])

        return Response({
            "public_id": str(invitation.public_id),
            "group_id": str(group.conversation.public_id),
            "invited_user_id": str(target.public_id),
            "status": invitation.status,
        }, status=201 if created else 200)


class CommunityGroupInvitationRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        invitation = CommunityGroupInvitation.objects.select_for_update().select_related(
            "group", "group__conversation"
        ).filter(public_id=public_id, invited_user=request.user).first()
        if not invitation:
            raise NotFound("دعوت‌نامه پیدا نشد.")
        if invitation.status != CommunityGroupInvitation.Status.PENDING:
            raise ValidationError("این دعوت‌نامه قبلاً پاسخ داده شده است.")
        decision = request.data.get("decision")
        if decision not in ["accept", "decline"]:
            raise ValidationError({"decision": "مقدار accept یا decline مجاز است."})

        if decision == "accept":
            if not invitation.group.is_active:
                raise ValidationError("این گروه دیگر فعال نیست.")
            participant, _ = Participant.objects.get_or_create(
                conversation=invitation.group.conversation,
                user=request.user,
                defaults={"is_active": True},
            )
            if not participant.is_active:
                participant.is_active = True
                participant.save(update_fields=["is_active"])
            invitation.status = CommunityGroupInvitation.Status.ACCEPTED
        else:
            invitation.status = CommunityGroupInvitation.Status.DECLINED
        invitation.responded_at = timezone.now()
        invitation.save(update_fields=["status", "responded_at"])
        return Response({"status": invitation.status, "group_id": str(invitation.group.conversation.public_id)})


class CommunityGroupJoinRequestListCreateView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "community_group_join_request"

    """ثبت درخواست عضویت و مشاهده درخواست‌ها توسط مالک گروه."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        group = CommunityGroup.objects.select_for_update().select_related("conversation").filter(
            conversation__public_id=public_id, is_active=True
        ).first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        if group.join_policy == CommunityGroup.JoinPolicy.INVITE_ONLY:
            raise PermissionDenied("این گروه فقط از طریق دعوت مالک قابل عضویت است.")
        if group.join_policy == CommunityGroup.JoinPolicy.OPEN:
            raise ValidationError("عضویت در گروه آزاد از مسیر عضویت مستقیم انجام می‌شود.")
        if group.created_by_id == request.user.id:
            raise ValidationError("مالک گروه از قبل عضو است.")
        if Participant.objects.filter(conversation=group.conversation, user=request.user, is_active=True).exists():
            raise ValidationError("شما هم‌اکنون عضو گروه هستید.")
        message = str(request.data.get("message", "")).strip()
        if len(message) > 500:
            raise ValidationError({"message": "متن درخواست حداکثر ۵۰۰ نویسه است."})

        join_request, created = CommunityGroupJoinRequest.objects.get_or_create(
            group=group, user=request.user, defaults={"message": message}
        )
        if not created:
            if join_request.status == CommunityGroupJoinRequest.Status.PENDING:
                return Response({"public_id": str(join_request.public_id), "status": join_request.status}, status=200)
            join_request.message = message
            join_request.status = CommunityGroupJoinRequest.Status.PENDING
            join_request.responded_by = None
            join_request.responded_at = None
            join_request.created_at = timezone.now()
            join_request.save(update_fields=["message", "status", "responded_by", "responded_at", "created_at"])
        return Response({
            "public_id": str(join_request.public_id),
            "group_id": str(group.conversation.public_id),
            "status": join_request.status,
        }, status=201 if created else 200)

    def get(self, request, public_id):
        group = CommunityGroup.objects.filter(
            conversation__public_id=public_id, is_active=True
        ).select_related("conversation").first()
        if not group:
            raise NotFound("گروه پیدا نشد.")
        if group.created_by_id != request.user.id:
            raise PermissionDenied("فقط مالک گروه می‌تواند درخواست‌های عضویت را ببیند.")
        requests = CommunityGroupJoinRequest.objects.filter(group=group).select_related("user")
        return Response([{
            "public_id": str(item.public_id),
            "user_id": str(item.user.public_id),
            "display_name": item.user.display_name or item.user.username,
            "message": item.message,
            "status": item.status,
            "created_at": item.created_at,
        } for item in requests])


class CommunityGroupJoinRequestRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        join_request = CommunityGroupJoinRequest.objects.select_for_update().select_related(
            "group", "group__conversation"
        ).filter(public_id=public_id).first()
        if not join_request:
            raise NotFound("درخواست عضویت پیدا نشد.")
        if join_request.group.created_by_id != request.user.id:
            raise PermissionDenied("فقط مالک گروه می‌تواند درخواست عضویت را بررسی کند.")
        if join_request.status != CommunityGroupJoinRequest.Status.PENDING:
            raise ValidationError("این درخواست قبلاً بررسی شده است.")
        decision = request.data.get("decision")
        if decision not in ["approve", "reject"]:
            raise ValidationError({"decision": "مقدار approve یا reject مجاز است."})

        if decision == "approve":
            if not join_request.group.is_active:
                raise ValidationError("این گروه دیگر فعال نیست.")
            participant, _ = Participant.objects.get_or_create(
                conversation=join_request.group.conversation,
                user=join_request.user,
                defaults={"is_active": True},
            )
            if not participant.is_active:
                participant.is_active = True
                participant.save(update_fields=["is_active"])
            join_request.status = CommunityGroupJoinRequest.Status.APPROVED
        else:
            join_request.status = CommunityGroupJoinRequest.Status.REJECTED
        join_request.responded_by = request.user
        join_request.responded_at = timezone.now()
        join_request.save(update_fields=["status", "responded_by", "responded_at"])
        return Response({"status": join_request.status, "group_id": str(join_request.group.conversation.public_id)})


class MyCommunityGroupInvitationsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        invitations = CommunityGroupInvitation.objects.filter(
            invited_user=request.user
        ).select_related("group", "group__conversation", "invited_by")
        return Response([{
            "public_id": str(item.public_id),
            "group_id": str(item.group.conversation.public_id),
            "group_title": item.group.conversation.title,
            "invited_by": item.invited_by.display_name or item.invited_by.username,
            "message": item.message,
            "status": item.status,
            "created_at": item.created_at,
            "responded_at": item.responded_at,
        } for item in invitations])


class CommunityGroupMemberManagementView(APIView):
    """خروج، حذف عضو و انتقال مالکیت با کنترل دسترسی مالک فعلی."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id, action):
        group = CommunityGroup.objects.select_for_update().select_related("conversation").filter(
            conversation__public_id=public_id, is_active=True
        ).first()
        if not group:
            raise NotFound("گروه پیدا نشد.")

        if action == "leave":
            if group.created_by_id == request.user.id:
                raise ValidationError("مالک پیش از خروج باید مالکیت گروه را به عضو دیگری منتقل کند.")
            participant = Participant.objects.filter(
                conversation=group.conversation, user=request.user, is_active=True
            ).first()
            if not participant:
                raise NotFound("عضویت فعالی پیدا نشد.")
            participant.is_active = False
            participant.save(update_fields=["is_active"])
            return Response({"left": True, "group_id": str(group.conversation.public_id)})

        if group.created_by_id != request.user.id:
            raise PermissionDenied("فقط مالک فعلی گروه می‌تواند این عملیات را انجام دهد.")

        target_id = request.data.get("user_id")
        try:
            target = User.objects.get(public_id=target_id, is_active=True)
        except (User.DoesNotExist, ValueError, TypeError):
            raise ValidationError({"user_id": "کاربر معتبر پیدا نشد."})

        if action == "remove":
            if target.id == request.user.id:
                raise ValidationError("مالک نمی‌تواند خودش را حذف کند؛ ابتدا مالکیت را منتقل کن.")
            participant = Participant.objects.filter(
                conversation=group.conversation, user=target, is_active=True
            ).first()
            if not participant:
                raise NotFound("عضو فعالی با این شناسه پیدا نشد.")
            participant.is_active = False
            participant.save(update_fields=["is_active"])
            return Response({"removed": True, "user_id": str(target.public_id)})

        if action == "transfer-owner":
            if target.id == request.user.id:
                raise ValidationError("این کاربر هم‌اکنون مالک گروه است.")
            participant = Participant.objects.filter(
                conversation=group.conversation, user=target, is_active=True
            ).first()
            if not participant:
                raise ValidationError("مالکیت فقط به عضو فعال گروه منتقل می‌شود.")
            group.created_by = target
            group.save(update_fields=["created_by"])
            return Response({
                "transferred": True,
                "new_owner_id": str(target.public_id),
            })

        raise NotFound("عملیات مدیریت اعضا شناخته‌شده نیست.")


class CancelCommunityGroupInvitationView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        invitation = CommunityGroupInvitation.objects.select_for_update().select_related(
            "group"
        ).filter(public_id=public_id).first()
        if not invitation:
            raise NotFound("دعوت‌نامه پیدا نشد.")
        if invitation.group.created_by_id != request.user.id:
            raise NotFound("دعوت‌نامه پیدا نشد.")
        if invitation.status != CommunityGroupInvitation.Status.PENDING:
            raise ValidationError("فقط دعوت‌نامه در انتظار را می‌توان لغو کرد.")
        invitation.status = CommunityGroupInvitation.Status.CANCELLED
        invitation.responded_at = timezone.now()
        invitation.save(update_fields=["status", "responded_at"])
        return Response({"status": invitation.status})
