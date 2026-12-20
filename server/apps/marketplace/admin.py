from django.contrib import admin

from .models import (
    SellerProfile, Product, Order, OrderItem, PaymentTransaction,
    StoreDiscountCode, StoreDiscountRedemption, PaymentCapture,
    SellerPaymentAllocation,
)

admin.site.register(SellerProfile)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(PaymentTransaction)
admin.site.register(StoreDiscountCode)
admin.site.register(StoreDiscountRedemption)
admin.site.register(PaymentCapture)
admin.site.register(SellerPaymentAllocation)
