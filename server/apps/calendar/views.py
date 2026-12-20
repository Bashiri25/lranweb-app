from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    CalendarEvent, EventParticipant, MeetingMinutes, MeetingDecision, MeetingActionItem,
    EventResource, ResourceReservation,
)
from .serializers import (
    CalendarEventSerializer,
    EventInviteSerializer,
    EventParticipantSerializer,
    EventResponseSerializer,
    MeetingMinutesInputSerializer,
    EventResourceSerializer,
    ResourceReservationInputSerializer,
    MeetingActionItemStatusSerializer,
)
from .services import find_schedule_conflict
from apps.notifications.models import Notification


class CalendarEventListCreateView(generics.ListCreateAPIView):
    serializer_class = CalendarEventSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "calendar_event_create"

    def get_throttles(self):
        if self.request.method == "POST":
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def get_queryset(self):
        user = self.request.user
        return (
            CalendarEvent.objects.select_related("organizer")
            .annotate(participant_count=Count("participants", distinct=True))
            .filter(status=CalendarEvent.Status.SCHEDULED)
            .filter(
                Q(visibility=CalendarEvent.Visibility.PUBLIC)
                | Q(organizer=user)
                | Q(participants__user=user)
            )
            .distinct()
            .order_by("starts_at")
        )

    @transaction.atomic
    def perform_create(self, serializer):
        # Lock the account row so two simultaneous requests cannot reserve
        # overlapping events for the same organizer.
        type(self.request.user).objects.select_for_update().get(pk=self.request.user.pk)
        event_data = serializer.validated_data
        conflict = find_schedule_conflict(
            user=self.request.user,
            starts_at=event_data["starts_at"],
            ends_at=event_data["ends_at"],
        )
        if conflict:
            raise ValidationError({"schedule": "با یکی از برنامه‌های ثبت‌شده شما تداخل زمانی دارد."})
        event = serializer.save(organizer=self.request.user)
        EventParticipant.objects.create(
            event=event,
            user=self.request.user,
            invited_by=self.request.user,
            role=EventParticipant.Role.HOST,
            response=EventParticipant.Response.ACCEPTED,
            responded_at=timezone.now(),
        )


User = get_user_model()


class CalendarEventDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_event(self, request, public_id):
        event = (
            CalendarEvent.objects.select_related("organizer")
            .annotate(participant_count=Count("participants", distinct=True))
            .filter(public_id=public_id, status=CalendarEvent.Status.SCHEDULED)
            .filter(
                Q(visibility=CalendarEvent.Visibility.PUBLIC)
                | Q(organizer=request.user)
                | Q(participants__user=request.user)
            )
            .first()
        )
        if event is None:
            raise NotFound("رویداد پیدا نشد.")
        return event

    def get(self, request, public_id):
        return Response(CalendarEventSerializer(self.get_event(request, public_id)).data)

    @transaction.atomic
    def patch(self, request, public_id):
        event = self.get_event(request, public_id)
        if event.organizer_id != request.user.id:
            raise NotFound("رویداد پیدا نشد.")
        type(request.user).objects.select_for_update().get(pk=request.user.pk)
        # Lock before reading accepted participants or validating the new schedule.
        event = CalendarEvent.objects.select_for_update().get(pk=event.pk)
        if event.status != CalendarEvent.Status.SCHEDULED:
            raise NotFound("رویداد پیدا نشد.")
        serializer = CalendarEventSerializer(event, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        new_start = serializer.validated_data.get("starts_at", event.starts_at)
        new_end = serializer.validated_data.get("ends_at", event.ends_at)
        time_changed = new_start != event.starts_at or new_end != event.ends_at
        if time_changed and event.participants.filter(
            response=EventParticipant.Response.ACCEPTED
        ).exclude(role=EventParticipant.Role.HOST).exists():
            raise ValidationError({
                "schedule": "پس از پذیرش حضور شرکت‌کنندگان، تغییر زمان مجاز نیست؛ رویداد را لغو و رویداد تازه‌ای ایجاد کنید."
            })
        conflict = find_schedule_conflict(
            user=request.user, starts_at=new_start, ends_at=new_end, exclude_event_id=event.id
        )
        if conflict:
            raise ValidationError({"schedule": "زمان جدید با یکی از برنامه‌های شما تداخل دارد."})
        reservations = list(
            ResourceReservation.objects.select_for_update()
            .filter(event=event, status=ResourceReservation.Status.RESERVED)
            .select_related("resource")
            .order_by("resource_id")
        )
        if time_changed:
            for reservation in reservations:
                EventResource.objects.select_for_update().get(pk=reservation.resource_id)
                resource_conflict = ResourceReservation.objects.filter(
                    resource_id=reservation.resource_id,
                    status=ResourceReservation.Status.RESERVED,
                    starts_at__lt=new_end,
                    ends_at__gt=new_start,
                ).exclude(event=event).exists()
                if resource_conflict:
                    raise ValidationError({
                        "schedule": f"منبع «{reservation.resource.name}» در زمان جدید در دسترس نیست."
                    })
        updated_event = serializer.save()
        if time_changed:
            for reservation in reservations:
                reservation.starts_at = new_start
                reservation.ends_at = new_end
                reservation.save(update_fields=["starts_at", "ends_at"])
            for participant in updated_event.participants.exclude(user=request.user):
                Notification.objects.create(
                    recipient=participant.user,
                    actor=request.user,
                    notification_type=Notification.Type.SYSTEM,
                    title="تغییر زمان رویداد",
                    body=f"زمان رویداد «{updated_event.title}» تغییر کرده است.",
                    target_type="calendar_event",
                    target_id=str(updated_event.public_id),
                )
        return Response(serializer.data)

    @transaction.atomic
    def delete(self, request, public_id):
        event = self.get_event(request, public_id)
        if event.organizer_id != request.user.id:
            raise NotFound("رویداد پیدا نشد.")
        event = CalendarEvent.objects.select_for_update().get(pk=event.pk)
        if event.status != CalendarEvent.Status.SCHEDULED:
            raise NotFound("رویداد پیدا نشد.")
        event.status = CalendarEvent.Status.CANCELLED
        event.save(update_fields=["status", "updated_at"])
        ResourceReservation.objects.filter(
            event=event,
            status=ResourceReservation.Status.RESERVED,
        ).update(
            status=ResourceReservation.Status.CANCELLED,
            cancelled_at=timezone.now(),
        )
        for participant in event.participants.exclude(user=request.user):
            Notification.objects.create(
                recipient=participant.user,
                actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="لغو رویداد",
                body=f"رویداد «{event.title}» لغو شد.",
                target_type="calendar_event",
                target_id=str(event.public_id),
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class CalendarEventInviteView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "calendar_event_invite"

    @transaction.atomic
    def post(self, request, public_id):
        event = get_object_or_404(
            CalendarEvent.objects.select_for_update(),
            public_id=public_id,
            organizer=request.user,
            status=CalendarEvent.Status.SCHEDULED,
        )
        serializer = EventInviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        invitee = serializer.context["invitee"]
        if invitee.pk == request.user.pk:
            raise ValidationError({"user_public_id": "نمی‌توانید خودتان را دعوت کنید."})
        participant, created = EventParticipant.objects.get_or_create(
            event=event,
            user=invitee,
            defaults={"invited_by": request.user},
        )
        if not created:
            if participant.response == EventParticipant.Response.ACCEPTED:
                raise ValidationError({"user_public_id": "این کاربر قبلاً حضورش را پذیرفته است."})
            participant.response = EventParticipant.Response.PENDING
            participant.invited_by = request.user
            participant.responded_at = None
            participant.save(update_fields=["response", "invited_by", "responded_at"])
        Notification.objects.create(
            recipient=invitee,
            actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="دعوت به رویداد",
            body=f"شما به رویداد «{event.title}» دعوت شده‌اید.",
            target_type="calendar_event",
            target_id=str(event.public_id),
        )
        return Response(
            {"invited": True, "user_public_id": str(invitee.public_id)},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class CalendarEventRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "calendar_event_response"

    @transaction.atomic
    def post(self, request, public_id):
        serializer = EventResponseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        response_value = serializer.validated_data["response"]
        # Use a consistent account-first lock order with event creation/editing.
        type(request.user).objects.select_for_update().get(pk=request.user.pk)
        event = get_object_or_404(
            CalendarEvent.objects.select_for_update(),
            public_id=public_id,
            status=CalendarEvent.Status.SCHEDULED,
        )
        participant = EventParticipant.objects.select_for_update().filter(
            event=event, user=request.user
        ).first()
        if participant is None or participant.role == EventParticipant.Role.HOST:
            raise NotFound("دعوت‌نامه پیدا نشد.")
        if response_value == EventParticipant.Response.ACCEPTED:
            accepted_count = event.participants.filter(
                response=EventParticipant.Response.ACCEPTED
            ).count()
            if event.capacity is not None and accepted_count >= event.capacity:
                raise ValidationError({"response": "ظرفیت رویداد تکمیل شده است."})
            reserved_resource_capacities = ResourceReservation.objects.filter(
                event=event,
                status=ResourceReservation.Status.RESERVED,
                resource__capacity__isnull=False,
            ).values_list("resource__capacity", flat=True)
            if any(accepted_count >= capacity for capacity in reserved_resource_capacities):
                raise ValidationError({"response": "ظرفیت اتاق یا منبع رزروشده تکمیل شده است."})
            conflict = find_schedule_conflict(
                user=request.user,
                starts_at=event.starts_at,
                ends_at=event.ends_at,
                exclude_event_id=event.id,
            )
            if conflict:
                raise ValidationError({"schedule": "این رویداد با یکی از برنامه‌های پذیرفته‌شده شما تداخل دارد."})
        participant.response = response_value
        participant.responded_at = timezone.now()
        participant.save(update_fields=["response", "responded_at"])
        Notification.objects.create(
            recipient=event.organizer,
            actor=request.user,
            notification_type=Notification.Type.SYSTEM,
            title="پاسخ دعوت رویداد",
            body=f"پاسخ دعوت «{event.title}» ثبت شد.",
            target_type="calendar_event",
            target_id=str(event.public_id),
        )
        return Response(EventParticipantSerializer(participant).data)


class CalendarEventParticipantsView(generics.ListAPIView):
    serializer_class = EventParticipantSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        event = CalendarEvent.objects.filter(public_id=self.kwargs["public_id"]).filter(
            Q(organizer=self.request.user)
            | Q(participants__user=self.request.user,
                participants__response=EventParticipant.Response.ACCEPTED)
        ).first()
        if event is None:
            raise NotFound("رویداد پیدا نشد.")
        return EventParticipant.objects.filter(event=event).select_related("user").order_by("invited_at")



class MeetingMinutesView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "calendar_minutes_write"

    def get_throttles(self):
        if self.request.method in ("PUT", "POST"):
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def _event_and_access(self, request, public_id):
        event = CalendarEvent.objects.filter(public_id=public_id).first()
        if event is None:
            raise NotFound("رویداد پیدا نشد.")
        is_host = event.organizer_id == request.user.id
        participant = EventParticipant.objects.filter(
            event=event,
            user=request.user,
            response=EventParticipant.Response.ACCEPTED,
        ).first()
        if not is_host and participant is None:
            raise NotFound("صورت‌جلسه پیدا نشد.")
        return event, is_host

    def get(self, request, public_id):
        event, is_host = self._event_and_access(request, public_id)
        minutes = MeetingMinutes.objects.filter(event=event).prefetch_related(
            "decisions", "action_items__assignee"
        ).first()
        if minutes is None or (minutes.status == MeetingMinutes.Status.DRAFT and not is_host):
            raise NotFound("صورت‌جلسه پیدا نشد.")
        return Response({
            "status": minutes.status,
            "summary": minutes.summary,
            "published_at": minutes.published_at,
            "decisions": [
                {"id": item.id, "title": item.title, "details": item.details}
                for item in minutes.decisions.all()
            ],
            "action_items": [
                {
                    "id": item.id,
                    "title": item.title,
                    "description": item.description,
                    "assignee_public_id": str(item.assignee.public_id),
                    "assignee_name": item.assignee.display_name or item.assignee.username,
                    "due_at": item.due_at,
                    "status": item.status,
                }
                for item in minutes.action_items.all()
            ],
        })

    @transaction.atomic
    def put(self, request, public_id):
        event, is_host = self._event_and_access(request, public_id)
        if not is_host:
            raise NotFound("صورت‌جلسه پیدا نشد.")
        event = CalendarEvent.objects.select_for_update().get(pk=event.pk)
        minutes = MeetingMinutes.objects.select_for_update().filter(event=event).first()
        if minutes and minutes.status == MeetingMinutes.Status.PUBLISHED:
            raise ValidationError({"status": "صورت‌جلسه منتشرشده قابل بازنویسی نیست."})
        serializer = MeetingMinutesInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        attendees = set(
            event.participants.filter(response=EventParticipant.Response.ACCEPTED)
            .values_list("user__public_id", flat=True)
        )
        attendees.add(event.organizer.public_id)
        assignee_ids = [item["assignee_public_id"] for item in data["action_items"]]
        if len(assignee_ids) != len(set(assignee_ids)):
            raise ValidationError({"action_items": "هر مسئول فقط یک بار در هر فهرست اقدام مجاز است."})
        if any(assignee_id not in attendees for assignee_id in assignee_ids):
            raise ValidationError({"action_items": "مسئول اقدام باید از شرکت‌کنندگان پذیرفته‌شده جلسه باشد."})
        assignees = {
            user.public_id: user
            for user in User.objects.filter(public_id__in=assignee_ids, is_active=True)
        }
        if len(assignees) != len(assignee_ids):
            raise ValidationError({"action_items": "یکی از مسئولان اقدام پیدا نشد یا غیرفعال است."})
        if minutes is None:
            minutes = MeetingMinutes.objects.create(
                event=event,
                summary=data["summary"],
                created_by=request.user,
                updated_by=request.user,
            )
        else:
            minutes.summary = data["summary"]
            minutes.updated_by = request.user
            minutes.save(update_fields=["summary", "updated_by", "updated_at"])
        minutes.decisions.all().delete()
        minutes.action_items.all().delete()
        MeetingDecision.objects.bulk_create([
            MeetingDecision(minutes=minutes, title=item["title"], details=item["details"])
            for item in data["decisions"]
        ])
        MeetingActionItem.objects.bulk_create([
            MeetingActionItem(
                minutes=minutes,
                title=item["title"],
                description=item["description"],
                assignee=assignees[item["assignee_public_id"]],
                due_at=item.get("due_at"),
            )
            for item in data["action_items"]
        ])
        return self.get(request, public_id)

    @transaction.atomic
    def post(self, request, public_id):
        event, is_host = self._event_and_access(request, public_id)
        if not is_host:
            raise NotFound("صورت‌جلسه پیدا نشد.")
        event = CalendarEvent.objects.select_for_update().get(pk=event.pk)
        minutes = MeetingMinutes.objects.select_for_update().filter(event=event).first()
        if minutes is None:
            raise ValidationError({"minutes": "ابتدا پیش‌نویس صورت‌جلسه را ثبت کنید."})
        if minutes.status != MeetingMinutes.Status.PUBLISHED:
            minutes.status = MeetingMinutes.Status.PUBLISHED
            minutes.published_at = timezone.now()
            minutes.updated_by = request.user
            minutes.save(update_fields=["status", "published_at", "updated_by", "updated_at"])
            for participant in event.participants.filter(
                response=EventParticipant.Response.ACCEPTED
            ).exclude(user=request.user):
                Notification.objects.create(
                    recipient=participant.user,
                    actor=request.user,
                    notification_type=Notification.Type.SYSTEM,
                    title="صورت‌جلسه منتشر شد",
                    body=f"صورت‌جلسه رویداد «{event.title}» منتشر شده است.",
                    target_type="calendar_event",
                    target_id=str(event.public_id),
                )
        return self.get(request, public_id)



class EventResourceListCreateView(generics.ListCreateAPIView):
    serializer_class = EventResourceSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "calendar_resource_write"

    def get_queryset(self):
        queryset = EventResource.objects.filter(is_active=True)
        starts_at = self.request.query_params.get("starts_at")
        ends_at = self.request.query_params.get("ends_at")
        if bool(starts_at) != bool(ends_at):
            raise ValidationError({"schedule": "برای بررسی دسترسی، هر دو زمان شروع و پایان لازم است."})
        if starts_at and ends_at:
            from django.utils.dateparse import parse_datetime
            start = parse_datetime(starts_at)
            end = parse_datetime(ends_at)
            if start is None or end is None or end <= start:
                raise ValidationError({"schedule": "بازه زمانی معتبر نیست."})
            if timezone.is_naive(start) or timezone.is_naive(end):
                raise ValidationError({"schedule": "زمان‌ها باید دارای منطقه زمانی باشند."})
            busy_ids = ResourceReservation.objects.filter(
                status=ResourceReservation.Status.RESERVED,
                starts_at__lt=end,
                ends_at__gt=start,
            ).values_list("resource_id", flat=True)
            queryset = queryset.exclude(id__in=busy_ids)
        return queryset.order_by("resource_type", "name")

    def create(self, request, *args, **kwargs):
        if not request.user.is_staff:
            raise NotFound("منبع پیدا نشد.")
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class CalendarEventResourceView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "calendar_resource_write"

    def _event(self, request, public_id):
        event = CalendarEvent.objects.filter(
            public_id=public_id,
            status=CalendarEvent.Status.SCHEDULED,
        ).first()
        if event is None:
            raise NotFound("رویداد پیدا نشد.")
        is_host = event.organizer_id == request.user.id
        is_attendee = event.participants.filter(
            user=request.user,
            response=EventParticipant.Response.ACCEPTED,
        ).exists()
        if not is_host and not is_attendee:
            raise NotFound("رویداد پیدا نشد.")
        return event, is_host

    def get(self, request, public_id):
        event, _ = self._event(request, public_id)
        reservations = ResourceReservation.objects.filter(
            event=event,
            status=ResourceReservation.Status.RESERVED,
            resource__is_active=True,
        ).select_related("resource", "booked_by")
        return Response([{
            "resource_public_id": str(item.resource.public_id),
            "name": item.resource.name,
            "resource_type": item.resource.resource_type,
            "location": item.resource.location,
            "starts_at": item.starts_at,
            "ends_at": item.ends_at,
            "booked_by": item.booked_by.display_name or item.booked_by.username,
        } for item in reservations])

    @transaction.atomic
    def post(self, request, public_id):
        event, is_host = self._event(request, public_id)
        if not is_host:
            raise NotFound("رویداد پیدا نشد.")
        event = CalendarEvent.objects.select_for_update().get(pk=event.pk)
        serializer = ResourceReservationInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resource = EventResource.objects.select_for_update().filter(
            public_id=serializer.validated_data["resource_public_id"],
            is_active=True,
        ).first()
        if resource is None:
            raise NotFound("منبع فعال پیدا نشد.")
        if resource.capacity is not None:
            accepted_count = event.participants.filter(
                response=EventParticipant.Response.ACCEPTED
            ).count()
            if accepted_count > resource.capacity:
                raise ValidationError({"resource": "تعداد افراد پذیرفته‌شده از ظرفیت منبع بیشتر است."})
            if event.capacity is not None and resource.capacity < event.capacity:
                raise ValidationError({"resource": "ظرفیت منبع از ظرفیت رویداد کمتر است."})
        conflict = ResourceReservation.objects.filter(
            resource=resource,
            status=ResourceReservation.Status.RESERVED,
            starts_at__lt=event.ends_at,
            ends_at__gt=event.starts_at,
        ).exclude(event=event).exists()
        if conflict:
            raise ValidationError({"resource": "این اتاق یا تجهیز در بازه زمانی رویداد رزرو شده است."})
        reservation, created = ResourceReservation.objects.get_or_create(
            resource=resource,
            event=event,
            defaults={
                "booked_by": request.user,
                "starts_at": event.starts_at,
                "ends_at": event.ends_at,
                "status": ResourceReservation.Status.RESERVED,
            },
        )
        if not created:
            if reservation.status == ResourceReservation.Status.RESERVED:
                raise ValidationError({"resource": "این منبع قبلاً برای همین رویداد رزرو شده است."})
            reservation.booked_by = request.user
            reservation.starts_at = event.starts_at
            reservation.ends_at = event.ends_at
            reservation.status = ResourceReservation.Status.RESERVED
            reservation.cancelled_at = None
            reservation.save(update_fields=[
                "booked_by", "starts_at", "ends_at", "status", "cancelled_at"
            ])
        return Response({
            "resource_public_id": str(resource.public_id),
            "name": resource.name,
            "status": reservation.status,
            "starts_at": reservation.starts_at,
            "ends_at": reservation.ends_at,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @transaction.atomic
    def delete(self, request, public_id, resource_public_id):
        event, is_host = self._event(request, public_id)
        if not is_host:
            raise NotFound("رویداد پیدا نشد.")
        event = CalendarEvent.objects.select_for_update().get(pk=event.pk)
        reservation = ResourceReservation.objects.select_for_update().filter(
            event=event,
            resource__public_id=resource_public_id,
            status=ResourceReservation.Status.RESERVED,
        ).first()
        if reservation is None:
            raise NotFound("رزرو منبع پیدا نشد.")
        reservation.status = ResourceReservation.Status.CANCELLED
        reservation.cancelled_at = timezone.now()
        reservation.save(update_fields=["status", "cancelled_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)



class MeetingActionItemStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "calendar_minutes_write"

    @transaction.atomic
    def patch(self, request, public_id, item_id):
        event = CalendarEvent.objects.filter(public_id=public_id).first()
        if event is None:
            raise NotFound("رویداد پیدا نشد.")
        event = CalendarEvent.objects.select_for_update().get(pk=event.pk)
        minutes = MeetingMinutes.objects.select_for_update().filter(
            event=event,
            status=MeetingMinutes.Status.PUBLISHED,
        ).first()
        if minutes is None:
            raise NotFound("اقدام منتشرشده پیدا نشد.")
        item = MeetingActionItem.objects.select_for_update().select_related(
            "assignee", "minutes__event__organizer"
        ).filter(pk=item_id, minutes=minutes).first()
        if item is None:
            raise NotFound("اقدام پیدا نشد.")

        is_host = event.organizer_id == request.user.id
        is_assignee = item.assignee_id == request.user.id
        if not is_host and not is_assignee:
            raise NotFound("اقدام پیدا نشد.")

        serializer = MeetingActionItemStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data["status"]
        old_status = item.status
        if new_status == old_status:
            return Response({"id": item.id, "status": item.status})

        host_transitions = {
            MeetingActionItem.Status.OPEN: {
                MeetingActionItem.Status.IN_PROGRESS,
                MeetingActionItem.Status.CANCELLED,
            },
            MeetingActionItem.Status.IN_PROGRESS: {
                MeetingActionItem.Status.OPEN,
                MeetingActionItem.Status.COMPLETED,
                MeetingActionItem.Status.CANCELLED,
            },
        }
        assignee_transitions = {
            MeetingActionItem.Status.OPEN: {MeetingActionItem.Status.IN_PROGRESS},
            MeetingActionItem.Status.IN_PROGRESS: {MeetingActionItem.Status.COMPLETED},
        }
        allowed = host_transitions if is_host else assignee_transitions
        if new_status not in allowed.get(old_status, set()):
            raise ValidationError({
                "status": "این تغییر وضعیت مجاز نیست یا اقدام در وضعیت نهایی قرار دارد."
            })

        item.status = new_status
        item.save(update_fields=["status", "updated_at"])
        recipient = event.organizer if is_assignee else item.assignee
        if recipient.pk != request.user.pk:
            Notification.objects.create(
                recipient=recipient,
                actor=request.user,
                notification_type=Notification.Type.SYSTEM,
                title="به‌روزرسانی اقدام جلسه",
                body=f"وضعیت اقدام «{item.title}» به‌روزرسانی شد.",
                target_type="calendar_event",
                target_id=str(event.public_id),
            )
        return Response({"id": item.id, "status": item.status})
