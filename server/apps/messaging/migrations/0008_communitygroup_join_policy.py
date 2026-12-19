from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("messaging", "0007_group_membership_workflows"),
    ]

    operations = [
        migrations.AddField(
            model_name="communitygroup",
            name="join_policy",
            field=models.CharField(
                choices=[
                    ("open", "عضویت آزاد"),
                    ("approval", "عضویت با تأیید مالک"),
                    ("invite_only", "فقط با دعوت"),
                ],
                default="open",
                max_length=16,
            ),
        ),
    ]
