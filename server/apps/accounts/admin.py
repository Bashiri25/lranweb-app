from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserConnection

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("پروفایل ایده‌آفرین", {
        "fields": ("public_id", "display_name", "headline", "bio", "skills", "profile_visibility", "phone_number", "phone_verified", "roles", "is_profile_complete")
    }),)
    readonly_fields = ("public_id",)
    list_display = ("username", "display_name", "email", "phone_number", "is_staff")


@admin.register(UserConnection)
class UserConnectionAdmin(admin.ModelAdmin):
    list_display = ("requester", "recipient", "status", "created_at", "responded_at")
    list_filter = ("status", "created_at")
    search_fields = ("requester__username", "recipient__username")
    readonly_fields = ("public_id", "created_at", "updated_at")
