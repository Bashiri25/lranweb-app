from django.contrib import admin
from .models import Workspace, Task, Milestone


class PrivateWorkspaceReadOnlyAdmin(admin.ModelAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Workspace)
class WorkspaceAdmin(PrivateWorkspaceReadOnlyAdmin):
    list_display = ("title", "idea", "owner", "created_at")
    search_fields = ("title", "idea__title", "owner__username")
    fields = ("public_id", "idea", "owner", "title", "created_at", "updated_at")
    readonly_fields = fields


@admin.register(Task)
class TaskAdmin(PrivateWorkspaceReadOnlyAdmin):
    list_display = ("title", "workspace", "assigned_to", "status", "priority", "due_at")
    list_filter = ("status", "priority")
    search_fields = ("title", "workspace__title", "assigned_to__username")
    fields = ("public_id", "workspace", "title", "assigned_to", "created_by", "status", "priority", "due_at", "created_at", "updated_at")
    readonly_fields = fields


@admin.register(Milestone)
class MilestoneAdmin(PrivateWorkspaceReadOnlyAdmin):
    list_display = ("title", "workspace", "target_date", "completed")
    list_filter = ("completed",)
    search_fields = ("title", "workspace__title")
    fields = ("public_id", "workspace", "title", "target_date", "completed", "created_at")
    readonly_fields = fields

# شرح وظایف و توضیحات خصوصی کاربران در پنل نمایش داده نمی‌شود.
