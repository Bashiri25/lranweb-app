import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL), ("commercial", "0013_manager_equity_opening_approval")]
    operations = [
        migrations.CreateModel(name="SupportTicket", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
            ("kind", models.CharField(choices=[("support", "درخواست پشتیبانی"), ("bug", "گزارش خطا"), ("report", "گزارش تخلف یا مشکل"), ("feedback", "نظر و پیشنهاد"), ("account", "مشکل حساب کاربری"), ("payment", "مشکل پرداخت و مالی"), ("other", "سایر موارد")], default="support", max_length=16)),
            ("subject", models.CharField(max_length=180)), ("description", models.TextField(max_length=10000)),
            ("priority", models.CharField(choices=[("low", "عادی"), ("normal", "متوسط"), ("high", "مهم"), ("urgent", "فوری")], default="normal", max_length=10)),
            ("status", models.CharField(choices=[("open", "جدید"), ("in_progress", "در حال بررسی"), ("waiting_user", "منتظر پاسخ کاربر"), ("resolved", "پاسخ داده‌شده"), ("closed", "بسته‌شده")], default="open", max_length=16)),
            ("last_message_at", models.DateTimeField(auto_now_add=True)), ("resolved_at", models.DateTimeField(blank=True, null=True)),
            ("closed_at", models.DateTimeField(blank=True, null=True)), ("created_at", models.DateTimeField(auto_now_add=True)), ("updated_at", models.DateTimeField(auto_now=True)),
            ("assigned_manager", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="assigned_support_tickets", to="commercial.platformmanageraccount")),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="support_tickets", to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-last_message_at", "-created_at"]}),
        migrations.CreateModel(name="SupportTicketMessage", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)), ("body", models.TextField(max_length=10000)),
            ("is_internal", models.BooleanField(default=False)), ("created_at", models.DateTimeField(auto_now_add=True)),
            ("sender", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="support_ticket_messages", to=settings.AUTH_USER_MODEL)),
            ("ticket", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="messages", to="support.supportticket")),
        ], options={"ordering": ["created_at", "pk"]}),
        migrations.AddIndex(model_name="supportticket", index=models.Index(fields=["status", "priority", "-last_message_at"], name="support_ticket_queue_idx")),
        migrations.AddIndex(model_name="supportticket", index=models.Index(fields=["user", "-created_at"], name="support_ticket_user_idx")),
        migrations.AddIndex(model_name="supportticketmessage", index=models.Index(fields=["ticket", "is_internal", "created_at"], name="support_message_thread_idx")),
    ]
