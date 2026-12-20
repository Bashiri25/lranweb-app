from django.db.models import Q
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SellerPaymentAllocation, StoreMembership


class SellerFinancialAllocationsView(APIView):
    """
    Read-only, store-scoped view of captured seller proceeds.
    These rows represent accrued receivables, not bank payouts or completed settlements.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        unknown = set(request.query_params) - {"limit", "offset"}
        if unknown:
            raise ValidationError({"query": "پارامتر جست‌وجوی ناشناخته است."})

        try:
            limit = int(request.query_params.get("limit", 50))
            offset = int(request.query_params.get("offset", 0))
        except (TypeError, ValueError):
            raise ValidationError({"pagination": "مقادیر صفحه‌بندی باید عدد صحیح باشند."})
        if limit < 1 or limit > 100 or offset < 0:
            raise ValidationError({"pagination": "limit باید بین ۱ تا ۱۰۰ و offset نامنفی باشد."})

        store_ids = [
            membership.seller_id
            for membership in StoreMembership.objects.filter(
                user=request.user, is_active=True
            ).only("seller_id", "permissions")
            if "view_finances" in membership.permissions
        ]
        scope = Q(seller__user=request.user)
        if store_ids:
            scope |= Q(seller_id__in=store_ids)

        queryset = (
            SellerPaymentAllocation.objects.filter(scope)
            .select_related("seller", "capture", "capture__order")
            .order_by("-capture__verified_at", "-pk")
        )
        total = queryset.count()
        rows = [{
            "allocation_id": item.pk,
            "store_id": item.seller_id,
            "store_name": item.seller.store_name,
            "order_public_id": str(item.capture.order.public_id),
            "currency": item.capture.currency,
            "captured_at": item.capture.verified_at,
            "subtotal_amount": item.subtotal_amount,
            "discount_amount": item.discount_amount,
            "platform_discount_amount": item.platform_discount_amount,
            "seller_payable_amount": item.seller_payable_amount,
            "commission_amount": item.commission_amount,
            "seller_receivable_amount": item.seller_receivable_amount,
            "commission_status": item.commission_status,
            "record_type": "accrued_receivable",
        } for item in queryset[offset:offset + limit]]

        return Response({
            "count": total,
            "limit": limit,
            "offset": offset,
            "results": rows,
            "notice": "این ارقام مطالبات ثبت‌شده پس از پرداخت تأییدشده‌اند؛ به معنی واریز بانکی یا تسویه نهایی نیستند.",
        })
