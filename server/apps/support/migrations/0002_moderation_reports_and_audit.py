import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("support", "0001_initial"),
        ("messaging", "0008_communitygroup_join_policy"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="supportticket", name="reported_conversation",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="moderation_reports", to="messaging.conversation",
            ),
        ),
        migrations.AddField(
            model_name="supportticket", name="reported_message",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="moderation_reports", to="messaging.message",
            ),
        ),
        migrations.AddField(
            model_name="supportticket", name="reported_user",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="moderation_cases_against", to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="supportticket", name="report_category",
            field=models.CharField(blank=True, default="", max_length=32),
        ),
        migrations.AddField(
            model_name="supportticket", name="reported_message_body_snapshot",
            field=models.TextField(blank=True, default="", max_length=5000),
        ),
        migrations.AddField(
            model_name="supportticket", name="reported_message_sender_snapshot",
            field=models.CharField(blank=True, default="", max_length=150),
        ),
        migrations.AddField(
            model_name="supportticket", name="reported_message_created_at_snapshot",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="supportticket", name="decision",
            field=models.CharField(
                blank=True, default="", max_length=24,
                choices=[
                    ("no_violation", "تخلفی احراز نشد"),
                    ("warning", "اخطار"),
                    ("content_removed", "حذف محتوا"),
                    ("temporary_restriction", "محدودیت موقت"),
                    ("permanent_ban", "مسدودسازی دائمی"),
                    ("referred", "ارجاع برای بررسی بیشتر"),
                ],
            ),
        ),
        migrations.AddField(
            model_name="supportticket", name="decision_note",
            field=models.TextField(blank=True, default="", max_length=3000),
        ),
        migrations.AddField(
            model_name="supportticket", name="decided_by",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="moderation_decisions_made", to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="supportticket", name="decided_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name="ModerationAuditLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(
                    choices=[
                        ("evidence_viewed", "مشاهده مستندات پرونده"),
                        ("decision_recorded", "ثبت رأی داوری"),
                        ("ticket_updated", "تغییر وضعیت پرونده"),
                    ],
                    max_length=24,
                )),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="moderation_audit_actions", to=settings.AUTH_USER_MODEL,
                )),
                ("conversation", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                    related_name="moderation_audit_logs", to="messaging.conversation",
                )),
                ("message", models.ForeignKey(
                    blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                    related_name="moderation_audit_logs", to="messaging.message",
                )),
                ("ticket", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="moderation_audit_logs", to="support.supportticket",
                )),
            ],
            options={"ordering": ["-created_at", "-pk"]},
        ),
        migrations.AddIndex(
            model_name="moderationauditlog",
            index=models.Index(fields=["ticket", "-created_at"], name="moderation_audit_ticket_idx"),
        ),
        migrations.AddIndex(
            model_name="moderationauditlog",
            index=models.Index(fields=["actor", "-created_at"], name="moderation_audit_actor_idx"),
        ),
    ]
