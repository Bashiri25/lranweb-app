from django.contrib import admin
from .models import SellerProfile, Product, Order, OrderItem, PaymentTransaction, StoreDiscountCode, StoreDiscountRedemption
admin.site.register(SellerProfile)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(PaymentTransaction)

admin.site.register(StoreDiscountCode)
admin.site.register(StoreDiscountRedemption)
\nadmin.site.register(PaymentCapture)\nadmin.site.register(SellerPaymentAllocation)\n