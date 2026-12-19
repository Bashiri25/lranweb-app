from django.contrib import admin
from .models import Idea, IdeaBookmark, IdeaComment, IdeaLike

@admin.register(Idea)
class IdeaAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "status", "visibility", "stage", "created_at")
    list_filter = ("status", "visibility", "stage", "industry")
    search_fields = ("title", "summary", "description", "owner__username")
    readonly_fields = ("public_id", "created_at", "updated_at", "published_at")

@admin.register(IdeaBookmark)
class IdeaBookmarkAdmin(admin.ModelAdmin):
    list_display = ("user", "idea", "created_at")
    search_fields = ("user__username", "idea__title")
