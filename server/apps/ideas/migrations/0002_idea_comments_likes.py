from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("ideas", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="IdeaComment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=__import__("uuid").uuid4, editable=False, unique=True)),
                ("body", models.CharField(max_length=2000)),
                ("is_deleted", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("author", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="idea_comments", to=settings.AUTH_USER_MODEL)),
                ("idea", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="comments", to="ideas.idea")),
                ("parent", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="replies", to="ideas.ideacomment")),
            ],
            options={"ordering": ["created_at"]},
        ),
        migrations.CreateModel(
            name="IdeaLike",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("idea", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="likes", to="ideas.idea")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="liked_ideas", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddIndex(
            model_name="ideacomment",
            index=models.Index(fields=["idea", "is_deleted", "created_at"], name="idea_comment_list_idx"),
        ),
        migrations.AddConstraint(
            model_name="idealike",
            constraint=models.UniqueConstraint(fields=("idea", "user"), name="unique_idea_like_user"),
        ),
    ]
