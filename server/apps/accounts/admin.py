from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("پروفایل ایده‌آفرین", {
        "fields": ("public_id", "display_name", "headline", "bio", "skills", "profile_visibility", "phone_number", "phone_verified", "roles", "is_profile_complete")
    }),)
    readonly_fields = ("public_id",)
    list_display = ("username", "display_name", "email", "phone_number", "is_staff")
