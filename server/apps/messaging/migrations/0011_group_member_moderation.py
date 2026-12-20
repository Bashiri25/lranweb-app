# Generated for group member moderation and immutable action history.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("messaging", "0010_group_join_requests"),
    ]

    operations = [
        migrations.CreateModel(
            name="CommunityGroupBan",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reason", models.CharField(blank=True, default="", max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("revoked_at", models.DateTimeField(blank=True, null=True)),
                ("banned_by", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="issued_community_group_bans",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("group", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="bans",
                    to="messaging.communitygroup",
                )),
                ("revoked_by", models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="revoked_community_group_bans",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("user", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="community_group_bans",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(revoked_at__isnull=True),
                        fields=("group", "user"),
                        name="unique_active_group_ban",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="CommunityGroupModerationLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(
                    choices=[("remove", "حذف از گروه"), ("ban", "مسدودسازی"), ("unban", "رفع مسدودسازی"), ("manager_add", "تعیین مدیر"), ("manager_remove", "لغو مدیریت"), ("request_approve", "تأیید درخواست عضویت"), ("request_reject", "رد درخواست عضویت")],
                    max_length=20,
                )),
                ("reason", models.CharField(blank=True, default="", max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="community_group_moderation_actions",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("group", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="moderation_logs",
                    to="messaging.communitygroup",
                )),
                ("target", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="community_group_moderation_events",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["group", "-created_at"], name="msg_grp_modlog_idx"),
                ],
            },
        ),
    ]
