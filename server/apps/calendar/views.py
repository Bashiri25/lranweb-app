from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CalendarEvent, EventParticipant
from .serializers import (
    CalendarEventSerializer,
    EventInviteSerializer,
    EventParticipantSerializer,
    EventResponseSerializer,
)
from .services import find_schedule_conflict


class CalendarEventListCreateView(generics.ListCreateAPIView):
    serializer_class = CalendarEventSerializer
    permission_classes = [permissions.IsAuthenticated]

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
        serializer = CalendarEventSerializer(event, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        new_start = serializer.validated_data.get("starts_at", event.starts_at)
        new_end = serializer.validated_data.get("ends_at", event.ends_at)
        conflict = find_schedule_conflict(
            user=request.user, starts_at=new_start, ends_at=new_end, exclude_event_id=event.id
        )
        if conflict:
            raise ValidationError({"schedule": "زمان جدید با یکی از برنامه‌های شما تداخل دارد."})
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, public_id):
        event = self.get_event(request, public_id)
        if event.organizer_id != request.user.id:
            raise NotFound("رویداد پیدا نشد.")
        event.status = CalendarEvent.Status.CANCELLED
        event.save(update_fields=["status", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class CalendarEventInviteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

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
        return Response(
            {"invited": True, "user_public_id": str(invitee.public_id)},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class CalendarEventRespondView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, public_id):
        serializer = EventResponseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        response_value = serializer.validated_data["response"]
        event = get_object_or_404(
            CalendarEvent.objects.select_for_update(),
            public_id=public_id,
            status=CalendarEvent.Status.SCHEDULED,
        )
        # Serialize RSVP decisions for one account to prevent accepting two
        # overlapping invitations concurrently.
        type(request.user).objects.select_for_update().get(pk=request.user.pk)
        participant = EventParticipant.objects.select_for_update().filter(
            event=event, user=request.user
        ).first()
        if participant is None or participant.role == EventParticipant.Role.HOST:
            raise NotFound("دعوت‌نامه پیدا نشد.")
        if response_value == EventParticipant.Response.ACCEPTED:
            if event.capacity is not None:
                accepted_count = event.participants.filter(
                    response=EventParticipant.Response.ACCEPTED
                ).count()
                if accepted_count >= event.capacity:
                    raise ValidationError({"response": "ظرفیت رویداد تکمیل شده است."})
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
        return Response(EventParticipantSerializer(participant).data)


class CalendarEventParticipantsView(generics.ListAPIView):
    serializer_class = EventParticipantSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        event = CalendarEvent.objects.filter(public_id=self.kwargs["public_id"]).filter(
            Q(organizer=self.request.user) | Q(participants__user=self.request.user)
        ).first()
        if event is None:
            raise NotFound("رویداد پیدا نشد.")
        return EventParticipant.objects.filter(event=event).select_related("user").order_by("invited_at")
