from django.contrib import admin
from .models import Team, TeamInvitation, TeamMembership, TeamRequest, TeamExpenseRequest, TeamBudget, TeamBudgetChange

admin.site.register(Team)
admin.site.register(TeamInvitation)
admin.site.register(TeamMembership)

admin.site.register(TeamRequest)
admin.site.register(TeamExpenseRequest)
admin.site.register(TeamBudget)
admin.site.register(TeamBudgetChange)
