from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0004_user_allow_personalized_recommendations"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="headline",
            field=models.CharField(blank=True, default="", max_length=140),
        ),
        migrations.AddField(
            model_name="user",
            name="bio",
            field=models.CharField(blank=True, default="", max_length=500),
        ),
        migrations.AddField(
            model_name="user",
            name="skills",
            field=models.CharField(blank=True, default="", max_length=240),
        ),
        migrations.AddField(
            model_name="user",
            name="profile_visibility",
            field=models.CharField(
                choices=[("public", "عمومی"), ("followers", "فقط دنبال‌کنندگان"), ("private", "خصوصی")],
                default="public",
                max_length=12,
            ),
        ),
    ]
