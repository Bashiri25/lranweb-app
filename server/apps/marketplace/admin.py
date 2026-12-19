from django.contrib import admin
from .models import SellerProfile, Product, Order, OrderItem, PaymentTransaction
admin.site.register(SellerProfile)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(PaymentTransaction)
