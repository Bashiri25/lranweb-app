from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Organization, OrganizationMember, EquityShare, DirectorInvestment,
    ShareTransferRequest, OrganizationRequest, OrganizationAuditEvent,
)
from apps.notifications.models import Notification

from .serializers import (
    DirectorInvestmentSerializer, ShareTransferCreateSerializer,
    OrganizationRequestSerializer,
)


def notify_directors(organization, *, actor, title, body, target_type, target_id, exclude_user_id=None):
    directors = OrganizationMember.objects.filter(
        organization=organization, is_director=True,
        status=OrganizationMember.Status.ACTIVE, user__is_active=True,
    )
    if exclude_user_id:
        directors = directors.exclude(user_id=exclude_user_id)
    Notification.objects.bulk_create([
        Notification(
            recipient=member.user, actor=actor,
            notification_type=Notification.Type.SYSTEM,
            title=title, body=body,
            target_type=target_type, target_id=str(target_id),
        )
        for member in directors.select_related("user")
    ])


def notify_user(user, *, actor, title, body, target_type, target_id):
    Notification.objects.create(
        recipient=user, actor=actor,
        notification_type=Notification.Type.SYSTEM,
        title=title, body=body,
        target_type=target_type, target_id=str(target_id),
    )


def notify_requester(member, *, actor, title, body, target_type, target_id):
    notify_user(
        member.user, actor=actor, title=title, body=body,
        target_type=target_type, target_id=target_id,
    )


def active_membership(user):
    return OrganizationMember.objects.select_related("organization", "user").filter(
        user=user, status=OrganizationMember.Status.ACTIVE,
        organization__is_active=True,
    ).order_by("id").first()


def require_membership(user):
    member = active_membership(user)
    if not member:
        raise serializers.ValidationError({"detail": "عضویت فعال در مجموعه پیدا نشد."})
    return member


def require_director(user):
    member = require_membership(user)
    if not member.is_director:
        from rest_framework.exceptions import PermissionDenied
        raise PermissionDenied("این عملیات فقط برای مدیران مجموعه مجاز است.")
    return member


class OrganizationProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        member = require_membership(request.user)
        return Response({
            "organization": member.organization.name,
            "member": {
                "public_id": str(member.public_id),
                "member_type": member.member_type,
                "position": member.position,
                "department": member.department,
                "is_director": member.is_director,
                "display_name": request.user.display_name,
                "username": request.user.username,
                "email": request.user.email,
                "city": request.user.city,
            },
        })


class DirectorInvestmentListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        member = require_director(request.user)
        rows = DirectorInvestment.objects.filter(
            organization=member.organization, investor=member
        ).select_related("idea")
        return Response(DirectorInvestmentSerializer(rows, many=True).data)

    def post(self, request):
        member = require_director(request.user)
        serializer = DirectorInvestmentSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        investment = serializer.save(organization=member.organization, investor=member)
        notify_user(
            investment.idea.owner, actor=request.user, title="پیشنهاد سرمایه‌گذاری جدید",
            body=f"یک مدیر برای ایده «{investment.idea.title}» پیشنهاد سرمایه‌گذاری ثبت کرده است.",
            target_type="director_investment", target_id=investment.public_id,
        ) if investment.idea.owner_id != request.user.id else None
        OrganizationAuditEvent.objects.create(
            organization=member.organization, actor=request.user,
            action="created", model_name="organization.DirectorInvestment",
            object_id=str(investment.public_id),
            summary="ثبت پیشنهاد سرمایه‌گذاری شخصی مدیر",
            changes={"amount": investment.amount, "currency": investment.currency,
                     "idea_public_id": str(investment.idea.public_id)},
        )
        return Response(DirectorInvestmentSerializer(investment).data, status=status.HTTP_201_CREATED)




class IncomingDirectorInvestmentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        rows = DirectorInvestment.objects.filter(
            idea__owner=request.user,
            status=DirectorInvestment.Status.SUBMITTED,
        ).select_related("idea", "investor__user")
        data = [{
            **DirectorInvestmentSerializer(item).data,
            "investor_name": item.investor.user.display_name or item.investor.user.username,
            "investor_username": item.investor.user.username,
        } for item in rows]
        return Response(data)


class DirectorInvestmentReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        decision = request.data.get("decision")
        if decision not in ("accept", "reject"):
            raise serializers.ValidationError({"decision": "تصمیم باید accept یا reject باشد."})
        with transaction.atomic():
            investment = get_object_or_404(
                DirectorInvestment.objects.select_for_update().select_related("idea__owner", "investor__user"),
                public_id=public_id,
                idea__owner=request.user,
                status=DirectorInvestment.Status.SUBMITTED,
            )
            investment.status = (
                DirectorInvestment.Status.ACCEPTED
                if decision == "accept"
                else DirectorInvestment.Status.REJECTED
            )
            investment.save(update_fields=["status", "updated_at"])
            notify_requester(
                investment.investor, actor=request.user,
                title="نتیجه پیشنهاد سرمایه‌گذاری",
                body="پیشنهاد سرمایه‌گذاری شخصی شما پذیرفته شد." if decision == "accept" else "پیشنهاد سرمایه‌گذاری شخصی شما رد شد.",
                target_type="director_investment", target_id=investment.public_id,
            )
            OrganizationAuditEvent.objects.create(
                organization=investment.organization, actor=request.user,
                action=decision, model_name="organization.DirectorInvestment",
                object_id=str(investment.public_id),
                summary="رسیدگی مالک ایده به پیشنهاد سرمایه‌گذاری مدیر",
                changes={"decision": decision},
            )
        return Response({
            "public_id": str(investment.public_id),
            "status": investment.status,
            "detail": "نتیجه به مدیر سرمایه‌گذار اطلاع داده شد.",
        })


class ShareTransferListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        member = require_director(request.user)
        rows = ShareTransferRequest.objects.filter(
            organization=member.organization
        ).select_related("requester__user", "recipient", "source_share", "reviewed_by")
        data = [{
            "public_id": str(row.public_id),
            "requester": row.requester.user.display_name or row.requester.user.username,
            "recipient": row.recipient.display_name or row.recipient.username,
            "source_share": str(row.source_share.public_id),
            "percentage": str(row.percentage),
            "reason": row.reason,
            "status": row.status,
            "review_note": row.review_note,
            "created_at": row.created_at,
            "reviewed_at": row.reviewed_at,
        } for row in rows]
        return Response(data)

    def post(self, request):
        member = require_director(request.user)
        serializer = ShareTransferCreateSerializer(
            data=request.data, context={"request": request, "member": member}
        )
        serializer.is_valid(raise_exception=True)
        transfer = serializer.save()
        notify_directors(
            member.organization, actor=request.user,
            title="درخواست انتقال سهام",
            body=f"{request.user.display_name or request.user.username} درخواست انتقال {transfer.percentage}٪ سهام را ثبت کرده است.",
            target_type="share_transfer", target_id=transfer.public_id,
            exclude_user_id=request.user.id,
        )
        OrganizationAuditEvent.objects.create(
            organization=member.organization, actor=request.user,
            action="created", model_name="organization.ShareTransferRequest",
            object_id=str(transfer.public_id),
            summary="درخواست انتقال سهم برای بررسی مدیر دیگر",
            changes={"percentage": str(transfer.percentage),
                     "recipient_user_id": transfer.recipient_id},
        )
        return Response({
            "public_id": str(transfer.public_id),
            "status": transfer.status,
            "detail": "درخواست برای بررسی مدیر دیگر ثبت شد؛ هنوز هیچ سهمی منتقل نشده است.",
        }, status=status.HTTP_201_CREATED)


class ShareTransferReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        reviewer = require_director(request.user)
        decision = request.data.get("decision")
        note = str(request.data.get("note", ""))[:500]
        if decision not in ("approve", "reject"):
            raise serializers.ValidationError({"decision": "تصمیم باید approve یا reject باشد."})

        with transaction.atomic():
            transfer = get_object_or_404(
                ShareTransferRequest.objects.select_for_update().select_related(
                    "organization", "requester", "source_share", "recipient"
                ),
                public_id=public_id, organization=reviewer.organization,
                status=ShareTransferRequest.Status.PENDING,
            )
            if transfer.requester_id == reviewer.id or transfer.requester.user_id == request.user.id:
                raise serializers.ValidationError({"detail": "مدیر درخواست‌دهنده نمی‌تواند درخواست خودش را تأیید کند."})
            if decision == "reject":
                transfer.status = ShareTransferRequest.Status.REJECTED
            else:
                today = timezone.localdate()
                effective_on = today + timedelta(days=1)
                source = EquityShare.objects.select_for_update().get(pk=transfer.source_share_id)
                if source.member_id != transfer.requester_id or source.organization_id != reviewer.organization_id:
                    raise serializers.ValidationError({"detail": "مالکیت سهم انتخاب‌شده دیگر معتبر نیست."})
                if source.effective_from > today or (source.effective_to and source.effective_to < effective_on):
                    raise serializers.ValidationError({"detail": "این سهم برای انتقال در تاریخ اجرا اعتبار ندارد."})
                if transfer.percentage > source.percentage:
                    raise serializers.ValidationError({"detail": "مقدار سهم قابل انتقال دیگر کافی نیست."})

                original_percentage = source.percentage
                original_end = source.effective_to
                source.effective_to = today
                source.save(update_fields=["effective_to"])

                remainder = original_percentage - transfer.percentage
                if remainder > 0:
                    EquityShare.objects.create(
                        organization=source.organization, member=transfer.requester,
                        percentage=remainder, effective_from=effective_on,
                        effective_to=original_end,
                        agreement_reference=f"TRANSFER:{transfer.public_id}",
                        notes="مانده سهم پس از انتقال تأییدشده",
                        recorded_by=request.user,
                    )
                recipient_member, _ = OrganizationMember.objects.get_or_create(
                    organization=source.organization, user=transfer.recipient,
                    defaults={
                        "member_type": OrganizationMember.MemberType.PARTNER,
                        "position": "شریک",
                    },
                )
                if recipient_member.status != OrganizationMember.Status.ACTIVE:
                    raise serializers.ValidationError({"detail": "حساب دریافت‌کننده عضو غیرفعال مجموعه است."})
                EquityShare.objects.create(
                    organization=source.organization, member=recipient_member,
                    percentage=transfer.percentage, effective_from=effective_on,
                    effective_to=original_end,
                    agreement_reference=f"TRANSFER:{transfer.public_id}",
                    notes="سهم دریافتی از انتقال تأییدشده",
                    recorded_by=request.user,
                )
                transfer.status = ShareTransferRequest.Status.APPROVED
                transfer.effective_on = effective_on

            transfer.reviewed_by = request.user
            transfer.review_note = note
            transfer.reviewed_at = timezone.now()
            transfer.save(update_fields=[
                "status", "reviewed_by", "review_note", "reviewed_at", "effective_on"
            ])
            notify_requester(
                transfer.requester, actor=request.user,
                title="نتیجه درخواست انتقال سهام",
                body="درخواست انتقال سهام شما تأیید شد." if decision == "approve" else "درخواست انتقال سهام شما رد شد.",
                target_type="share_transfer", target_id=transfer.public_id,
            )
            OrganizationAuditEvent.objects.create(
                organization=reviewer.organization, actor=request.user,
                action="approved" if decision == "approve" else "rejected",
                model_name="organization.ShareTransferRequest",
                object_id=str(transfer.public_id),
                summary="رسیدگی مدیر دوم به درخواست انتقال سهام",
                changes={"decision": decision, "percentage": str(transfer.percentage),
                         "effective_on": str(transfer.effective_on or "")},
            )
        return Response({
            "public_id": str(transfer.public_id),
            "status": transfer.status,
            "effective_on": transfer.effective_on,
            "detail": "درخواست بررسی شد؛ انتقال از تاریخ اعلام‌شده معتبر است." if decision == "approve" else "درخواست رد شد.",
        })


class OrganizationRequestListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        member = require_membership(request.user)
        rows = OrganizationRequest.objects.filter(organization=member.organization)
        if not member.is_director:
            rows = rows.filter(requester=member)
        rows = rows.select_related("requester__user", "reviewed_by")
        return Response(OrganizationRequestSerializer(rows, many=True).data)

    def post(self, request):
        member = require_membership(request.user)
        serializer = OrganizationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = OrganizationRequest.objects.create(
            organization=member.organization, requester=member,
            request_type=serializer.validated_data["request_type"],
            subject=serializer.validated_data["subject"],
            description=serializer.validated_data["description"],
        )
        notify_directors(
            member.organization, actor=request.user,
            title="درخواست جدید از عضو مجموعه",
            body=f"{request.user.display_name or request.user.username}: {item.subject}",
            target_type="organization_request", target_id=item.public_id,
            exclude_user_id=request.user.id,
        )
        OrganizationAuditEvent.objects.create(
            organization=member.organization, actor=request.user,
            action="created", model_name="organization.OrganizationRequest",
            object_id=str(item.public_id), summary="ثبت درخواست عضو مجموعه",
            changes={"request_type": item.request_type},
        )
        return Response(OrganizationRequestSerializer(item).data, status=status.HTTP_201_CREATED)


class OrganizationRequestReviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, public_id):
        director = require_director(request.user)
        decision = request.data.get("decision")
        note = str(request.data.get("note", ""))[:1000]
        if decision not in ("approve", "reject"):
            raise serializers.ValidationError({"decision": "تصمیم باید approve یا reject باشد."})
        with transaction.atomic():
            item = get_object_or_404(
                OrganizationRequest.objects.select_for_update(),
                organization=director.organization, public_id=public_id,
                status=OrganizationRequest.Status.PENDING,
            )
            if item.requester.user_id == request.user.id:
                raise serializers.ValidationError({"detail": "نمی‌توانید درخواست خودتان را بررسی کنید."})
            item.status = OrganizationRequest.Status.APPROVED if decision == "approve" else OrganizationRequest.Status.REJECTED
            item.reviewed_by = request.user
            item.review_note = note
            item.reviewed_at = timezone.now()
            item.save(update_fields=["status", "reviewed_by", "review_note", "reviewed_at"])
            notify_requester(
                item.requester, actor=request.user,
                title="نتیجه درخواست شما",
                body="درخواست شما تأیید شد." if decision == "approve" else "درخواست شما رد شد.",
                target_type="organization_request", target_id=item.public_id,
            )
            OrganizationAuditEvent.objects.create(
                organization=director.organization, actor=request.user,
                action=decision, model_name="organization.OrganizationRequest",
                object_id=str(item.public_id), summary="رسیدگی به درخواست کارمند",
                changes={"decision": decision},
            )
        return Response(OrganizationRequestSerializer(item).data)
