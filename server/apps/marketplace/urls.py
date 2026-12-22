from django.urls import path
from .store_access import StoreMembersView, StoreMemberDetailView
from .inventory import StoreInventoryView
from .variants import StoreProductVariantsView, StoreProductVariantDetailView
from .cart import ShoppingCartView, ShoppingCartItemView
from .equity_initialization_views import PlatformEquityInitializationProposalView, PlatformEquityInitializationDecisionView
from .platform_equity_views import PlatformEquityOverviewView, PlatformEquityTransferListCreateView, PlatformEquityTransferDecisionView, PlatformEquityLedgerHistoryView
from .employee_requests import EmployeeRequestListCreateView, EmployeeRequestDecisionView
from .views import (
    MySellerProfileView, MySellerStoresView, MySellerStoreDetailView, PublicStoreDetailView, ProductListCreateView, ProductDetailView,
    ProductPublishView, OrderCreateView, MyOrdersView, SellerOrdersView,
    OrderPaymentIntentView, ZarinpalCallbackView, MyPaymentTransactionsView, OrderCancelView,
    StoreDiscountCodeListCreateView, StoreDiscountCodeDetailView,
    PlatformChangeRequestListCreateView, PlatformChangeDecisionView, PlatformChangeCancelView, PlatformCommercialOverviewView, PlatformAdminGrantListCreateView, PlatformAdminGrantRevokeView, PlatformAdminSelfProfileView,
)

urlpatterns = [
    path("platform-admin/equity/", PlatformEquityOverviewView.as_view(), name="platform-equity-overview"),
    path("platform-admin/equity/ledger/", PlatformEquityLedgerHistoryView.as_view(), name="platform-equity-ledger-history"),
    path("platform-admin/equity/transfers/", PlatformEquityTransferListCreateView.as_view(), name="platform-equity-transfer-list-create"),
    path("platform-admin/equity/transfers/<int:pk>/decision/", PlatformEquityTransferDecisionView.as_view(), name="platform-equity-transfer-decision"),
    path("platform-admin/equity/initialization-proposals/", PlatformEquityInitializationProposalView.as_view(), name="platform-equity-initialization-proposals"),
    path("platform-admin/equity/initialization-proposals/<int:pk>/decision/", PlatformEquityInitializationDecisionView.as_view(), name="platform-equity-initialization-decision"),
    path("platform-admin/profile/", PlatformAdminSelfProfileView.as_view(), name="platform-admin-profile"),
    path("platform-admin/employee-requests/", EmployeeRequestListCreateView.as_view(), name="platform-employee-request-list-create"),
    path("platform-admin/employee-requests/<uuid:public_id>/decision/", EmployeeRequestDecisionView.as_view(), name="platform-employee-request-decision"),
    path("platform-admin/access-grants/", PlatformAdminGrantListCreateView.as_view(), name="platform-admin-grants"),
    path("platform-admin/access-grants/<int:pk>/revoke/", PlatformAdminGrantRevokeView.as_view(), name="platform-admin-grant-revoke"),
    path("platform-admin/overview/", PlatformCommercialOverviewView.as_view(), name="platform-commercial-overview"),
    path("platform-admin/change-requests/", PlatformChangeRequestListCreateView.as_view(), name="platform-change-request-list-create"),
    path("platform-admin/change-requests/<int:pk>/decision/", PlatformChangeDecisionView.as_view(), name="platform-change-request-decision"),
    path("platform-admin/change-requests/<int:pk>/cancel/", PlatformChangeCancelView.as_view(), name="platform-change-request-cancel"),
    path("seller/discount-codes/", StoreDiscountCodeListCreateView.as_view(), name="store-discount-code-list-create"),
    path("seller/discount-codes/<int:pk>/", StoreDiscountCodeDetailView.as_view(), name="store-discount-code-detail"),
    path("seller/me/", MySellerProfileView.as_view(), name="seller-profile"),
    path("seller/stores/", MySellerStoresView.as_view(), name="seller-store-list-create"),
    path("seller/stores/<int:pk>/", MySellerStoreDetailView.as_view(), name="seller-store-detail"),
    path("seller/stores/<int:store_id>/members/", StoreMembersView.as_view(), name="seller-store-members"),
    path("seller/stores/<int:store_id>/members/<int:member_id>/", StoreMemberDetailView.as_view(), name="seller-store-member-detail"),
    path("seller/stores/<int:store_id>/inventory/movements/", StoreInventoryView.as_view(), name="seller-store-inventory-movements"),
    path("seller/stores/<int:store_id>/products/<uuid:product_id>/variants/", StoreProductVariantsView.as_view(), name="seller-store-product-variants"),
    path("seller/stores/<int:store_id>/products/<uuid:product_id>/variants/<uuid:variant_id>/", StoreProductVariantDetailView.as_view(), name="seller-store-product-variant-detail"),
    path("store/<str:slug>/", PublicStoreDetailView.as_view(), name="public-store-detail"),
    path("products/", ProductListCreateView.as_view(), name="product-list-create"),
    path("products/<uuid:public_id>/", ProductDetailView.as_view(), name="product-detail"),
    path("products/<uuid:public_id>/publish/", ProductPublishView.as_view(), name="product-publish"),
    path("cart/", ShoppingCartView.as_view(), name="shopping-cart"),
    path("cart/items/", ShoppingCartItemView.as_view(), name="shopping-cart-item-create"),
    path("cart/items/<int:item_id>/", ShoppingCartItemView.as_view(), name="shopping-cart-item-detail"),
    path("orders/", OrderCreateView.as_view(), name="order-create"),
    path("orders/mine/", MyOrdersView.as_view(), name="my-orders"),
    path("orders/seller/", SellerOrdersView.as_view(), name="seller-orders"),
    path("orders/<uuid:public_id>/payment-intent/", OrderPaymentIntentView.as_view(), name="order-payment-intent"),
    path("orders/<uuid:public_id>/cancel/", OrderCancelView.as_view(), name="order-cancel"),
    path("payments/mine/", MyPaymentTransactionsView.as_view(), name="my-payment-transactions"),
    path("payments/zarinpal/callback/", ZarinpalCallbackView.as_view(), name="zarinpal-payment-callback"),
]
