from django.contrib import admin
from .models import AgreementTemplate, Agreement, AgreementParty
admin.site.register(AgreementTemplate)
admin.site.register(Agreement)
admin.site.register(AgreementParty)
