from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import ExpertProfile, ServiceListing, ServiceRequest
from .serializers import ExpertProfileSerializer, ServiceListingSerializer, ServiceRequestSerializer

class ExpertListView(generics.ListAPIView):
    serializer_class = ExpertProfileSerializer
    permission_classes = [permissions.AllowAny]
    def get_queryset(self):
        qs = ExpertProfile.objects.select_related("user").filter(is_available=True, user__is_active=True)
        skill, city, q = (self.request.query_params.get(k) for k in ("skill", "city", "q"))
        if skill: qs = qs.filter(skills__contains=[skill])
        if city: qs = qs.filter(city__iexact=city)
        if q: qs = qs.filter(Q(headline__icontains=q) | Q(bio__icontains=q))
        return qs

class MyExpertProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ExpertProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_object(self):
        profile, _ = ExpertProfile.objects.get_or_create(
            user=self.request.user, defaults={"headline": self.request.user.display_name or self.request.user.username}
        )
        return profile

class ServiceListCreateView(generics.ListCreateAPIView):
    serializer_class = ServiceListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    def get_queryset(self):
        qs = ServiceListing.objects.select_related("provider").filter(status=ServiceListing.Status.ACTIVE)
        category, q = self.request.query_params.get("category"), self.request.query_params.get("q")
        if category: qs = qs.filter(category__iexact=category)
        if q: qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if self.request.user.is_authenticated:
            qs = qs | ServiceListing.objects.filter(provider=self.request.user)
        return qs.distinct()
    def perform_create(self, serializer):
        serializer.save(provider=self.request.user)

class ServiceDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ServiceListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    lookup_field = "public_id"
    def get_queryset(self):
        qs = ServiceListing.objects.select_related("provider")
        visible_publicly = Q(status=ServiceListing.Status.ACTIVE)
        if self.request.user.is_authenticated:
            return qs.filter(visible_publicly | Q(provider=self.request.user))
        return qs.filter(visible_publicly)
    def get_object(self):
        obj = super().get_object()
        if obj.provider_id != self.request.user.id:
            if self.request.method not in permissions.SAFE_METHODS or obj.status != ServiceListing.Status.ACTIVE:
                raise PermissionDenied("به این خدمت دسترسی نداری.")
        return obj

class ServicePublishView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request, public_id):
        try:
            item = ServiceListing.objects.get(public_id=public_id, provider=request.user)
        except ServiceListing.DoesNotExist:
            return Response({"detail": "خدمت پیدا نشد."}, status=404)
        if not item.title.strip() or not item.description.strip() or not item.category.strip():
            return Response({"detail": "عنوان، توضیحات و دسته‌بندی الزامی است."}, status=400)
        item.status = ServiceListing.Status.ACTIVE
        item.save(update_fields=["status", "updated_at"])
        return Response(ServiceListingSerializer(item).data)

class ServiceRequestListCreateView(generics.ListCreateAPIView):
    serializer_class = ServiceRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return ServiceRequest.objects.filter(Q(customer=self.request.user) | Q(listing__provider=self.request.user))
    def perform_create(self, serializer):
        listing = serializer.validated_data["listing"]
        if listing.provider_id == self.request.user.id:
            raise PermissionDenied("نمی‌توانی برای خدمت خودت درخواست ثبت کنی.")
        if listing.status != ServiceListing.Status.ACTIVE:
            raise PermissionDenied("این خدمت در حال حاضر فعال نیست.")
        serializer.save(customer=self.request.user)
