from django.contrib.auth import get_user_model
from django.db.models import Q
from django.http import FileResponse
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied, NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import SecureDocument, DocumentAccess, DocumentAuditLog
from .permissions import can_access_document
from .serializers import SecureDocumentSerializer, DocumentAccessSerializer

User = get_user_model()

def audit(request, document, action):
    DocumentAuditLog.objects.create(document=document, actor=request.user if request.user.is_authenticated else None,
        action=action, ip_address=request.META.get("REMOTE_ADDR"))

class DocumentListCreateView(generics.ListCreateAPIView):
    serializer_class = SecureDocumentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return SecureDocument.objects.filter(is_active=True, classification="public")
        now = timezone.now()
        return SecureDocument.objects.filter(is_active=True).filter(
            Q(owner=self.request.user) | Q(classification="public") |
            (Q(access_grants__user=self.request.user, access_grants__revoked_at__isnull=True) &
             (Q(access_grants__expires_at__isnull=True) | Q(access_grants__expires_at__gt=now)))
        ).distinct()
    def perform_create(self, serializer):
        doc = serializer.save(owner=self.request.user)
        audit(self.request, doc, "created")

class DocumentDetailView(APIView):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    def get_document(self, request, public_id):
        try: doc = SecureDocument.objects.get(public_id=public_id, is_active=True)
        except SecureDocument.DoesNotExist: raise NotFound("سند پیدا نشد.")
        if not can_access_document(request.user, doc):
            raise NotFound("سند پیدا نشد.")
        return doc
    def get(self, request, public_id):
        doc = self.get_document(request, public_id)
        audit(request, doc, "viewed")
        return Response(SecureDocumentSerializer(doc, context={"request": request}).data)
    def patch(self, request, public_id):
        doc = self.get_document(request, public_id)
        if doc.owner_id != request.user.id: raise PermissionDenied("فقط مالک سند می‌تواند آن را ویرایش کند.")
        serializer = SecureDocumentSerializer(doc, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        audit(request, doc, "updated")
        return Response(serializer.data)
    def delete(self, request, public_id):
        doc = self.get_document(request, public_id)
        if doc.owner_id != request.user.id: raise PermissionDenied("فقط مالک سند می‌تواند آن را حذف کند.")
        doc.is_active = False
        doc.save(update_fields=["is_active", "updated_at"])
        audit(request, doc, "deactivated")
        return Response(status=204)

class DocumentDownloadView(APIView):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    def get(self, request, public_id):
        try:
            doc = SecureDocument.objects.get(public_id=public_id, is_active=True)
        except SecureDocument.DoesNotExist:
            raise NotFound("سند پیدا نشد.")
        if not can_access_document(request.user, doc):
            raise NotFound("سند پیدا نشد.")
        if not doc.file:
            raise NotFound("برای این سند فایلی ثبت نشده است.")
        try:
            stream = doc.file.open("rb")
        except (FileNotFoundError, OSError):
            raise NotFound("فایل سند در دسترس نیست.")
        audit(request, doc, "downloaded")
        response = FileResponse(stream, as_attachment=True, filename=doc.file.name.rsplit("/", 1)[-1])
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response

class DocumentGrantView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try: doc = SecureDocument.objects.get(public_id=public_id, owner=request.user, is_active=True)
        except SecureDocument.DoesNotExist: raise NotFound("سند پیدا نشد.")
        try: user = User.objects.get(public_id=request.data.get("user_id"))
        except (User.DoesNotExist, ValueError, TypeError): raise NotFound("کاربر مقصد پیدا نشد.")
        raw_expiry = request.data.get("expires_at")
        if raw_expiry:
            from django.utils.dateparse import parse_datetime
            expiry = parse_datetime(raw_expiry)
            # تاریخ باید همراه منطقه زمانی باشد تا مقایسه آن با زمان سرور امن باشد.
            if not expiry or timezone.is_naive(expiry):
                raise ValidationError({"expires_at": "تاریخ باید معتبر و همراه منطقه زمانی باشد."})
            if expiry <= timezone.now():
                raise ValidationError({"expires_at": "تاریخ انقضا باید در آینده باشد."})
        else: expiry = None
        grant, created = DocumentAccess.objects.update_or_create(
            document=doc, user=user,
            defaults={"granted_by": request.user, "expires_at": expiry, "revoked_at": None}
        )
        audit(request, doc, "access_granted")
        return Response(DocumentAccessSerializer(grant).data, status=201 if created else 200)
    def delete(self, request, public_id):
        try: doc = SecureDocument.objects.get(public_id=public_id, owner=request.user, is_active=True)
        except SecureDocument.DoesNotExist: raise NotFound("سند پیدا نشد.")
        try: user = User.objects.get(public_id=request.data.get("user_id"))
        except (User.DoesNotExist, ValueError, TypeError): raise NotFound("کاربر مقصد پیدا نشد.")
        grant = DocumentAccess.objects.filter(document=doc, user=user, revoked_at__isnull=True).first()
        if grant:
            grant.revoked_at = timezone.now()
            grant.save(update_fields=["revoked_at"])
            audit(request, doc, "access_revoked")
        return Response(status=204)

class DocumentAccessListView(generics.ListAPIView):
    serializer_class = DocumentAccessSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return DocumentAccess.objects.filter(document__public_id=self.kwargs["public_id"], document__owner=self.request.user)
