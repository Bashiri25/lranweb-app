import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0005_team_expense_request"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="TeamBudget",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("limit_amount", models.DecimalField(decimal_places=2, max_digits=14)),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("team", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="budget", to="teams.team")),
                ("updated_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="team_budgets_updated", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddConstraint(model_name="teambudget", constraint=models.CheckConstraint(condition=models.Q(limit_amount__gt=0), name="team_budget_limit_positive")),
    ]
