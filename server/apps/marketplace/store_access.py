from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SellerProfile, StoreMembership, StoreAccessAudit


User = get_user_model()
STORE_PERMISSION_CODES = {code for code, _label in StoreMembership.PERMISSION_CHOICES}


def store_has_permission(user, store, permission_code):
    """Owner always has access; collaborators need an active store-scoped grant."""
    if not user or not user.is_authenticated:
        return False
    if store.user_id == user.id:
        return True
    membership = StoreMembership.objects.filter(
        seller=store, user=user, is_active=True
    ).only("permissions").first()
    return bool(membership and permission_code in membership.permissions)


class StoreMembershipSerializer(serializers.ModelSerializer):
    user_public_id = serializers.UUIDField(source="user.public_id", read_only=True)
    display_name = serializers.CharField(source="user.display_name", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = StoreMembership
        fields = ["id", "user_public_id", "display_name", "username", "permissions", "is_active", "created_at"]
        read_only_fields = ["id", "user_public_id", "display_name", "username", "created_at"]

    def validate_permissions(self, value):
        if not isinstance(value, list) or any(not isinstance(code, str) for code in value) or len(value) != len(set(value)):
            raise serializers.ValidationError("فهرست مجوزها معتبر نیست.")
        invalid = set(value) - STORE_PERMISSION_CODES
        if invalid:
            raise serializers.ValidationError("یک یا چند مجوز ناشناخته است.")
        return value


class StoreMembersView(APIView):
    permission_classes = [IsAuthenticated]

    def get_store(self, pk):
        return get_object_or_404(SellerProfile, pk=pk)

    def check_member_admin(self, request, store):
        if not store_has_permission(request.user, store, "manage_members"):
            raise PermissionDenied("برای مدیریت اعضای این فروشگاه مجوز لازم را نداری.")

    def get(self, request, store_id):
        store = self.get_store(store_id)
        self.check_member_admin(request, store)
        members = StoreMembership.objects.filter(seller=store).select_related("user", "invited_by")
        return Response(StoreMembershipSerializer(members, many=True).data)

    def post(self, request, store_id):
        store = self.get_store(store_id)
        self.check_member_admin(request, store)
        public_id = request.data.get("user_public_id")
        if not public_id:
            raise ValidationError({"user_public_id": "شناسه عمومی حساب عضو الزامی است."})
        try:
            public_id = serializers.UUIDField().run_validation(public_id)
        except serializers.ValidationError:
            raise ValidationError({"user_public_id": "شناسه حساب معتبر نیست."})
        member_user = get_object_or_404(User, public_id=public_id, is_active=True)
        if member_user.pk == store.user_id:
            raise ValidationError({"user_public_id": "مالک فروشگاه از قبل دسترسی کامل دارد."})
        raw_permissions = request.data.get("permissions", [])
        if not isinstance(raw_permissions, list) or any(not isinstance(code, str) for code in raw_permissions) or len(raw_permissions) != len(set(raw_permissions)):
            raise ValidationError({"permissions": "فهرست مجوزها معتبر نیست."})
        if set(raw_permissions) - STORE_PERMISSION_CODES:
            raise ValidationError({"permissions": "یک یا چند مجوز ناشناخته است."})
        if request.user.pk != store.user_id:
            actor_membership = StoreMembership.objects.filter(
                seller=store, user=request.user, is_active=True
            ).first()
            if "manage_members" in raw_permissions or not set(raw_permissions).issubset(set(actor_membership.permissions if actor_membership else [])):
                raise PermissionDenied("مدیر عضو نمی‌تواند مجوزی بیشتر از دسترسی خودش واگذار کند.")
        with transaction.atomic():
            membership, created = StoreMembership.objects.select_for_update().get_or_create(
                seller=store, user=member_user,
                defaults={"permissions": raw_permissions, "invited_by": request.user, "is_active": True},
            )
            if not created:
                if membership.is_active:
                    raise ValidationError({"user_public_id": "این عضو قبلاً به فروشگاه اضافه شده است."})
                membership.permissions = raw_permissions
                membership.invited_by = request.user
                membership.is_active = True
                membership.save(update_fields=["permissions", "invited_by", "is_active", "updated_at"])
            StoreAccessAudit.objects.create(
                seller=store, actor=request.user, target_user=member_user,
                action="member_added" if created else "member_reactivated",
                details={"permissions": raw_permissions},
            )
        return Response(StoreMembershipSerializer(membership).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class StoreMemberDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_objects(self, request, store_id, member_id):
        store = get_object_or_404(SellerProfile, pk=store_id)
        if not store_has_permission(request.user, store, "manage_members"):
            raise PermissionDenied("برای مدیریت اعضای این فروشگاه مجوز لازم را نداری.")
        membership = get_object_or_404(StoreMembership.objects.select_related("user"), pk=member_id, seller=store)
        return store, membership

    def patch(self, request, store_id, member_id):
        store, membership = self.get_objects(request, store_id, member_id)
        if "is_active" in request.data and request.user.pk != store.user_id:
            raise PermissionDenied("غیرفعال‌کردن دسترسی اعضا فقط در اختیار مالک است.")
        serializer = StoreMembershipSerializer(membership, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        new_permissions = serializer.validated_data.get("permissions", membership.permissions)
        if request.user.pk != store.user_id:
            actor_membership = StoreMembership.objects.filter(
                seller=store, user=request.user, is_active=True
            ).first()
            if "manage_members" in new_permissions or not set(new_permissions).issubset(set(actor_membership.permissions if actor_membership else [])):
                raise PermissionDenied("مدیر عضو نمی‌تواند مجوزی بیشتر از دسترسی خودش واگذار کند.")
        with transaction.atomic():
            updated = serializer.save()
            StoreAccessAudit.objects.create(
                seller=store, actor=request.user, target_user=updated.user,
                action="member_permissions_updated",
                details={"permissions": updated.permissions, "is_active": updated.is_active},
            )
        return Response(StoreMembershipSerializer(updated).data)

    def delete(self, request, store_id, member_id):
        store, membership = self.get_objects(request, store_id, member_id)
        if request.user.pk != store.user_id:
            raise PermissionDenied("حذف دسترسی اعضا فقط در اختیار مالک است.")
        with transaction.atomic():
            membership.is_active = False
            membership.save(update_fields=["is_active", "updated_at"])
            StoreAccessAudit.objects.create(
                seller=store, actor=request.user, target_user=membership.user,
                action="member_access_revoked", details={},
            )
        return Response(status=status.HTTP_204_NO_CONTENT)
