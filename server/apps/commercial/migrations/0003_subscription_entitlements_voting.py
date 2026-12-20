from django.db import migrations, models
from decimal import Decimal


class Migration(migrations.Migration):
    dependencies = [("commercial", "0002_discount_redemption_status")]
    operations = [
        migrations.AddField(
            model_name="subscriptionplan", name="features",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name="subscriptionplan", name="voting_enabled",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="subscriptionplan", name="voting_weight",
            field=models.DecimalField(decimal_places=2, default=Decimal("1"), max_digits=7),
        ),
        migrations.AddField(
            model_name="subscriptionplan", name="voting_scopes",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="subscriptionplan", name="votes_per_period",
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="subscriptionplan", name="vote_period_days",
            field=models.PositiveSmallIntegerField(default=30),
        ),
    ]
