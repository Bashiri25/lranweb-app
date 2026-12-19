import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("teams", "0006_teambudget"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name="TeamBudgetChange", fields=[
        ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
        ("previous_limit", models.DecimalField(blank=True, decimal_places=2, max_digits=14, null=True)),
        ("new_limit", models.DecimalField(decimal_places=2, max_digits=14)),
        ("previous_currency", models.CharField(blank=True, max_length=3)),
        ("new_currency", models.CharField(max_length=3)),
        ("created_at", models.DateTimeField(auto_now_add=True)),
        ("changed_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="team_budget_changes", to=settings.AUTH_USER_MODEL)),
        ("team", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="budget_changes", to="teams.team")),
    ], options={"ordering": ["-created_at"]})]
