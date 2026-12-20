from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0013_platform_admin_accounts_and_grants"),
    ]

    operations = [
        migrations.AddField(
            model_name="storediscountredemption",
            name="item_allocations",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
