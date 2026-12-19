from django.contrib import admin
from .models import ExpertProfile, ServiceListing, ServiceRequest

admin.site.register(ExpertProfile)
admin.site.register(ServiceListing)
admin.site.register(ServiceRequest)
