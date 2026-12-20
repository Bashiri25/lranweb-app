from django.contrib import admin

from .models import Extension


@admin.register(Extension)
class ExtensionAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "version", "status", "publisher", "updated_at")
    list_filter = ("status",)
    search_fields = ("name", "slug", "publisher")
    readonly_fields = ("public_id", "created_at", "updated_at", "reviewed_at")
