# Generated for community group invitation and join-request workflows.

import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("messaging", "0006_communitygroup_created_by_communitygroup_description"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CommunityGroupInvitation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("message", models.CharField(blank=True, default="", max_length=500)),
                ("status", models.CharField(choices=[("pending", "در انتظار"), ("accepted", "پذیرفته‌شده"), ("declined", "ردشده"), ("cancelled", "لغوشده")], default="pending", max_length=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("responded_at", models.DateTimeField(blank=True, null=True)),
                ("group", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="invitations", to="messaging.communitygroup")),
                ("invited_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sent_community_group_invitations", to=settings.AUTH_USER_MODEL)),
                ("invited_user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="community_group_invitations", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="communitygroupinvitation",
            constraint=models.UniqueConstraint(fields=("group", "invited_user"), name="unique_group_invitation_user"),
        ),
        migrations.CreateModel(
            name="CommunityGroupJoinRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("message", models.CharField(blank=True, default="", max_length=500)),
                ("status", models.CharField(choices=[("pending", "در انتظار"), ("approved", "تأییدشده"), ("rejected", "ردشده"), ("cancelled", "لغوشده")], default="pending", max_length=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("responded_at", models.DateTimeField(blank=True, null=True)),
                ("group", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="join_requests", to="messaging.communitygroup")),
                ("responded_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reviewed_community_group_requests", to=settings.AUTH_USER_MODEL)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="community_group_join_requests", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="communitygroupjoinrequest",
            constraint=models.UniqueConstraint(fields=("group", "user"), name="unique_group_join_request_user"),
        ),
    ]
