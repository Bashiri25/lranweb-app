from django.contrib import admin
from .models import InvestmentProposal, EquityHolder, EquityChange, EquityTransfer
admin.site.register(InvestmentProposal)
admin.site.register(EquityHolder)
admin.site.register(EquityChange)\nadmin.site.register(EquityTransfer)
