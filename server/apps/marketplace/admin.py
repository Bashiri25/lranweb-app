from django.contrib import admin
from .models import SellerProfile, Product, Order, OrderItem

admin.site.register(SellerProfile)
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)
