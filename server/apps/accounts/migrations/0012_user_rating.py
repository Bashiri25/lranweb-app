import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0011_user_session"),
    ]

    operations = [
        migrations.CreateModel(
            name="UserRating",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("score", models.PositiveSmallIntegerField()),
                ("reason", models.CharField(max_length=1000)),
                ("response", models.CharField(blank=True, max_length=1000)),
                ("responded_at", models.DateTimeField(blank=True, null=True)),
                ("is_hidden", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("author", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="given_ratings", to=settings.AUTH_USER_MODEL)),
                ("connection", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="ratings", to="accounts.userconnection")),
                ("subject", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="received_ratings", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="userrating",
            constraint=models.UniqueConstraint(fields=("author", "subject"), name="unique_user_peer_rating"),
        ),
        migrations.AddConstraint(
            model_name="userrating",
            constraint=models.CheckConstraint(condition=models.Q(("score__gte", 1), ("score__lte", 5)), name="user_rating_score_1_to_5"),
        ),
        migrations.AddConstraint(
            model_name="userrating",
            constraint=models.CheckConstraint(condition=models.Q(("author", models.F("subject")), _negated=True), name="user_rating_users_differ"),
        ),
        migrations.AddIndex(
            model_name="userrating",
            index=models.Index(fields=["subject", "is_hidden", "-created_at"], name="user_rating_public_idx"),
        ),
    ]
