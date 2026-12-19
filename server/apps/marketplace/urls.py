from django.urls import path
from .views import (
    MySellerProfileView, ProductListCreateView, ProductDetailView,
    ProductPublishView, OrderCreateView, MyOrdersView, SellerOrdersView,
    OrderPaymentIntentView, MyPaymentTransactionsView, OrderCancelView,
    SellerFulfillmentUpdateView, ConfirmOrderDeliveryView, SellerSettlementListView,
    ManagerSettlementListView, PlatformFinanceSummaryView, MarkSellerSettlementPaidView,
)

urlpatterns = [
    path("seller/me/", MySellerProfileView.as_view(), name="seller-profile"),
    path("products/", ProductListCreateView.as_view(), name="product-list-create"),
    path("products/<uuid:public_id>/", ProductDetailView.as_view(), name="product-detail"),
    path("products/<uuid:public_id>/publish/", ProductPublishView.as_view(), name="product-publish"),
    path("orders/", OrderCreateView.as_view(), name="order-create"),
    path("orders/mine/", MyOrdersView.as_view(), name="my-orders"),
    path("orders/seller/", SellerOrdersView.as_view(), name="seller-orders"),
    path("orders/<uuid:public_id>/payment-intent/", OrderPaymentIntentView.as_view(), name="order-payment-intent"),
    path("orders/<uuid:public_id>/cancel/", OrderCancelView.as_view(), name="order-cancel"),
    path("payments/mine/", MyPaymentTransactionsView.as_view(), name="my-payment-transactions"),
    path("orders/<uuid:public_id>/fulfillment/", SellerFulfillmentUpdateView.as_view(), name="seller-order-fulfillment"),
    path("orders/<uuid:public_id>/confirm-delivery/", ConfirmOrderDeliveryView.as_view(), name="confirm-order-delivery"),
    path("seller/settlements/", SellerSettlementListView.as_view(), name="seller-settlements"),
    path("manager/settlements/", ManagerSettlementListView.as_view(), name="manager-settlements"),
    path("manager/settlements/<uuid:public_id>/mark-paid/", MarkSellerSettlementPaidView.as_view(), name="mark-settlement-paid"),
    path("manager/finance-summary/", PlatformFinanceSummaryView.as_view(), name="platform-finance-summary"),
]
