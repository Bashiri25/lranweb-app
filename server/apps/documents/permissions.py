from django.db.models import Q
from django.utils import timezone
from .models import DocumentAccess

def can_access_document(user, document):
    if not document.is_active:
        return False
    if not user or not user.is_authenticated:
        return document.classification == "public"
    if document.owner_id == user.id or document.classification == "public":
        return True
    return DocumentAccess.objects.filter(
        document=document, user=user, revoked_at__isnull=True
    ).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())).exists()
