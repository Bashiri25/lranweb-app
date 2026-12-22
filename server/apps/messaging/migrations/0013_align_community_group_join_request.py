# Align the committed schema with the current CommunityGroupJoinRequest model.
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("messaging", "0012_message_edit_history"),
        migrations.swappable_dependency("accounts.User"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="communitygroupjoinrequest",
            options={"ordering": ["created_at"]},
        ),
        migrations.RemoveConstraint(
            model_name="communitygroupjoinrequest",
            name="unique_pending_group_join_request",
        ),
        migrations.AlterField(
            model_name="communitygroupjoinrequest",
            name="message",
            field=models.TextField(blank=True, default="", max_length=500),
        ),
        migrations.AlterField(
            model_name="communitygroupjoinrequest",
            name="reviewed_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="reviewed_community_group_requests",
                to="accounts.user",
            ),
        ),
        migrations.AlterField(
            model_name="communitygroupjoinrequest",
            name="status",
            field=models.CharField(
                choices=[
                    ("pending", "در انتظار بررسی"),
                    ("approved", "تأیید شده"),
                    ("rejected", "رد شده"),
                ],
                default="pending",
                max_length=16,
            ),
        ),
        migrations.AddConstraint(
            model_name="communitygroupjoinrequest",
            constraint=models.UniqueConstraint(
                condition=models.Q(status="pending"),
                fields=("group", "user"),
                name="one_pending_group_join_request",
            ),
        ),
    ]
