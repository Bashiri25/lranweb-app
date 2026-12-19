from django.contrib import admin
from .models import InvestmentProposal, EquityHolder, EquityChange
admin.site.register(InvestmentProposal)
admin.site.register(EquityHolder)
admin.site.register(EquityChange)
