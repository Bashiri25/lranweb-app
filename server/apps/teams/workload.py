from collections import defaultdict
from datetime import timedelta

from django.utils import timezone
from rest_framework import permissions
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Team, TeamMembership, TeamRole, TeamTask
from django.contrib.auth import get_user_model


class TeamWorkloadView(APIView):
    """Manager-only workload and schedule-conflict report based on explicit task estimates."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, team_id):
        team = Team.objects.filter(public_id=team_id).first()
        if not team:
            raise NotFound("تیم پیدا نشد.")
        is_manager = team.owner_id == request.user.id or TeamMembership.objects.filter(
            team=team, user=request.user, role=TeamRole.LEAD
        ).exists()
        if not is_manager:
            if TeamMembership.objects.filter(team=team, user=request.user).exists():
                raise PermissionDenied("گزارش ظرفیت کاری فقط برای مالک و سرپرستان تیم قابل مشاهده است.")
            raise NotFound("تیم پیدا نشد.")

        now = timezone.now()
        active_statuses = [TeamTask.Status.TODO, TeamTask.Status.IN_PROGRESS, TeamTask.Status.BLOCKED]
        task_queryset = TeamTask.objects.filter(team=team, status__in=active_statuses)
        total_active_tasks = task_queryset.count()
        task_limit = 1000
        tasks = list(task_queryset.select_related("assignee").order_by(
            "assignee_id", "planned_start_at", "due_at"
        )[:task_limit])
        by_member = defaultdict(list)
        for task in tasks:
            if task.assignee_id:
                by_member[task.assignee_id].append(task)

        member_ids = {team.owner_id} | set(
            TeamMembership.objects.filter(team=team).values_list("user_id", flat=True)
        )
        User = get_user_model()
        users = User.objects.filter(id__in=member_ids).order_by("id")
        members, conflicts = [], []
        for member in users:
            assigned = by_member.get(member.id, [])
            scheduled = [task for task in assigned if task.planned_start_at and task.estimated_minutes]
            scheduled.sort(key=lambda task: task.planned_start_at)
            for index, first in enumerate(scheduled):
                if len(conflicts) >= 200:
                    break
                first_end = first.planned_start_at + timedelta(minutes=first.estimated_minutes)
                for second in scheduled[index + 1:]:
                    if second.planned_start_at >= first_end:
                        break
                    second_end = second.planned_start_at + timedelta(minutes=second.estimated_minutes)
                    if first.planned_start_at < second_end and second.planned_start_at < first_end:
                        overlap = min(first_end, second_end) - max(first.planned_start_at, second.planned_start_at)
                        if len(conflicts) >= 200:
                            break
                        conflicts.append({
                            "user_id": str(member.public_id),
                            "user_name": member.display_name,
                            "first_task": {"public_id": str(first.public_id), "title": first.title,
                                           "starts_at": first.planned_start_at, "ends_at": first_end},
                            "second_task": {"public_id": str(second.public_id), "title": second.title,
                                            "starts_at": second.planned_start_at, "ends_at": second_end},
                            "overlap_minutes": int(overlap.total_seconds() // 60),
                        })
            estimated = sum(task.estimated_minutes or 0 for task in assigned)
            members.append({
                "user_id": str(member.public_id),
                "name": member.display_name,
                "active_assigned_tasks": len(assigned),
                "scheduled_tasks": len(scheduled),
                "estimated_minutes": estimated,
                "estimated_hours": round(estimated / 60, 2),
                "overdue_tasks": sum(1 for task in assigned if task.due_at and task.due_at < now),
                "without_schedule": sum(1 for task in assigned if not task.planned_start_at),
                "without_estimate": sum(1 for task in assigned if task.estimated_minutes is None),
            })
        members.sort(key=lambda item: (-item["overdue_tasks"], -item["estimated_minutes"], item["name"]))
        return Response({
            "team": {"public_id": str(team.public_id), "title": team.title},
            "generated_at": now,
            "method": "estimated_minutes_from_planned_start",
            "members": members,
            "conflicts": conflicts,
            "truncated": total_active_tasks > task_limit or len(conflicts) >= 200,
            "summary": {
                "active_tasks": total_active_tasks,
                "tasks_analyzed": len(tasks),
                "unassigned_tasks": sum(1 for task in tasks if not task.assignee_id),
                "schedule_conflicts": len(conflicts),
            },
        })
