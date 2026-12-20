from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0020_commission_allocation_recovery"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="managercommissionpayoutrequest",
            constraint=models.UniqueConstraint(
                fields=("provider_reference",),
                condition=~Q(provider_reference=""),
                name="mgr_payout_provider_ref_uniq",
            ),
        ),
    ]
