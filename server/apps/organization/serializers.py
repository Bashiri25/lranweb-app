from rest_framework import serializers
from django.utils import timezone
from django.contrib.auth import get_user_model
User = get_user_model()

from .models import (
    OrganizationMember, EquityShare, DirectorInvestment,
    ShareTransferRequest, OrganizationRequest,
)


class MemberSummarySerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(source="user.display_name", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = OrganizationMember
        fields = ("public_id", "display_name", "username", "position", "department", "member_type", "is_director")


class DirectorInvestmentSerializer(serializers.ModelSerializer):
    idea_title = serializers.CharField(source="idea.title", read_only=True)

    class Meta:
        model = DirectorInvestment
        fields = ("public_id", "idea", "idea_title", "amount", "currency",
                  "proposed_equity_percent", "terms", "status", "submitted_at", "created_at")
        read_only_fields = ("public_id", "status", "submitted_at", "created_at")

    def validate_idea(self, idea):
        from apps.ideas.models import IdeaStatus
        if idea.status != IdeaStatus.PUBLISHED or idea.visibility != "public":
            raise serializers.ValidationError("فقط ایده‌های منتشرشده و عمومی قابل انتخاب هستند.")
        return idea

    def create(self, validated_data):
        validated_data["status"] = DirectorInvestment.Status.SUBMITTED
        validated_data["submitted_at"] = timezone.now()
        return super().create(validated_data)


class ShareTransferCreateSerializer(serializers.ModelSerializer):
    source_share = serializers.SlugRelatedField(
        slug_field="public_id", queryset=EquityShare.objects.all()
    )
    recipient = serializers.SlugRelatedField(
        slug_field="username", queryset=User.objects.filter(is_active=True)
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        member = self.context.get("member")
        if member:
            self.fields["source_share"].queryset = EquityShare.objects.filter(
                organization=member.organization, member=member
            )

    class Meta:
        model = ShareTransferRequest
        fields = ("public_id", "source_share", "recipient", "percentage", "reason", "status", "created_at")
        read_only_fields = ("public_id", "status", "created_at")

    def validate(self, attrs):
        request = self.context["request"]
        member = self.context["member"]
        source = attrs["source_share"]
        recipient = attrs["recipient"]
        if not member.is_director:
            raise serializers.ValidationError("فقط مدیران می‌توانند درخواست انتقال سهام ثبت کنند.")
        if source.member_id != member.id or source.organization_id != member.organization_id:
            raise serializers.ValidationError({"source_share": "این سهم متعلق به حساب شما نیست."})
        today = timezone.localdate()
        if source.effective_from > today or (source.effective_to and source.effective_to < today):
            raise serializers.ValidationError({"source_share": "این سهم در حال حاضر معتبر نیست."})
        if not recipient.is_active:
            raise serializers.ValidationError({"recipient": "حساب دریافت‌کننده فعال نیست."})
        if recipient.id == member.user_id:
            raise serializers.ValidationError({"recipient": "نمی‌توانید سهم را به خودتان منتقل کنید."})
        from .models import OrganizationMember
        active_directors = OrganizationMember.objects.filter(
            organization=member.organization, is_director=True,
            status=OrganizationMember.Status.ACTIVE,
        ).count()
        if active_directors < 2:
            raise serializers.ValidationError({"detail": "برای انتقال سهام باید مدیر دوم فعال باشد."})
        if attrs["percentage"] > source.percentage:
            raise serializers.ValidationError({"percentage": "مقدار انتقال از سهم انتخاب‌شده بیشتر است."})
        return attrs

    def create(self, validated_data):
        member = self.context["member"]
        return ShareTransferRequest.objects.create(
            organization=member.organization, requester=member, **validated_data
        )


class OrganizationRequestSerializer(serializers.ModelSerializer):
    requester_name = serializers.CharField(source="requester.user.display_name", read_only=True)
    requester_username = serializers.CharField(source="requester.user.username", read_only=True)
    reviewed_by_name = serializers.CharField(source="reviewed_by.display_name", read_only=True)

    class Meta:
        model = OrganizationRequest
        fields = ("public_id", "request_type", "subject", "description", "status",
                  "requester_name", "requester_username", "reviewed_by_name",
                  "review_note", "created_at", "reviewed_at")
        read_only_fields = ("public_id", "status", "requester_name", "requester_username",
                            "reviewed_by_name", "review_note", "created_at", "reviewed_at")

