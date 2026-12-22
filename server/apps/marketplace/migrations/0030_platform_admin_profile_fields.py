from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0029_employee_request_permission"),
    ]

    operations = [
        migrations.AddField(
            model_name="platformadminaccount",
            name="position",
            field=models.CharField(blank=True, default="", max_length=120),
        ),
        migrations.AddField(
            model_name="platformadminaccount",
            name="bio",
            field=models.CharField(blank=True, default="", max_length=1000),
        ),
        migrations.AddField(
            model_name="platformadminaccount",
            name="avatar_url",
            field=models.URLField(blank=True, default="", max_length=500),
        ),
        migrations.AddField(
            model_name="platformadminaccount",
            name="profile_completed",
            field=models.BooleanField(default=False),
        ),
    ]
