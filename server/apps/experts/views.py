from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ExpertProfile, ServiceListing, ServiceRequest
from .serializers import (
    ExpertDirectoryQuerySerializer,
    ExpertProfileSerializer,
    ServiceListingSerializer,
    ServiceRequestSerializer,
)


class ExpertListView(generics.ListAPIView):
    serializer_class = ExpertProfileSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        query = ExpertDirectoryQuerySerializer(data=self.request.query_params)
        query.is_valid(raise_exception=True)
        filters = query.validated_data

        queryset = ExpertProfile.objects.select_related("user").filter(
            is_available=True,
            user__is_active=True,
        )
        skill = filters.get("skill")
        city = filters.get("city")
        search = filters.get("q")
        if skill:
            queryset = queryset.filter(skills__contains=[skill])
        if city:
            queryset = queryset.filter(city__iexact=city)
        if search:
            queryset = queryset.filter(
                Q(headline__icontains=search) | Q(bio__icontains=search)
            )
        return queryset


class MyExpertProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ExpertProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        profile, _ = ExpertProfile.objects.get_or_create(
            user=self.request.user,
            defaults={"headline": self.request.user.display_name or self.request.user.username},
        )
        return profile


class ServiceListCreateView(generics.ListCreateAPIView):
    serializer_class = ServiceListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        queryset = ServiceListing.objects.select_related("provider").filter(
            status=ServiceListing.Status.ACTIVE
        )
        category, search = (
            self.request.query_params.get("category"),
            self.request.query_params.get("q"),
        )
        if category:
            queryset = queryset.filter(category__iexact=category)
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )
        if self.request.user.is_authenticated:
            queryset = queryset | ServiceListing.objects.filter(provider=self.request.user)
        return queryset.distinct()

    def perform_create(self, serializer):
        serializer.save(provider=self.request.user)


class ServiceDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ServiceListingSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"

    def get_queryset(self):
        return ServiceListing.objects.select_related("provider")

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
        return ServiceRequest.objects.filter(
            Q(customer=self.request.user) | Q(listing__provider=self.request.user)
        )

    def perform_create(self, serializer):
        listing = serializer.validated_data["listing"]
        if listing.provider_id == self.request.user.id:
            raise PermissionDenied("نمی‌توانی برای خدمت خودت درخواست ثبت کنی.")
        if listing.status != ServiceListing.Status.ACTIVE:
            raise PermissionDenied("این خدمت در حال حاضر فعال نیست.")
        serializer.save(customer=self.request.user)
