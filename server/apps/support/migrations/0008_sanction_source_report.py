import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("support", "0007_account_user_reports"),
    ]

    operations = [
        migrations.AddField(
            model_name="accountsanction",
            name="source_report",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="sanctions",
                to="support.accountuserreport",
            ),
        ),
    ]
