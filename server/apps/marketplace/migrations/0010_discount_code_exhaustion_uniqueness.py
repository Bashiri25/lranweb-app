from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0009_seller_payable_and_platform_subsidy"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="storediscountcode",
            name="uniq_active_discount_code",
        ),
        migrations.AddConstraint(
            model_name="storediscountcode",
            constraint=models.UniqueConstraint(
                condition=models.Q(
                    ("deleted_at__isnull", True),
                    ("is_active", True),
                    ("is_exhausted", False),
                ),
                fields=("code",),
                name="uniq_active_discount_code",
            ),
        ),
    ]
