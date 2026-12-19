from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsOwnerOrPublicReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return obj.visibility == "public" and obj.status == "published" or obj.owner_id == request.user.id
        return obj.owner_id == request.user.id
