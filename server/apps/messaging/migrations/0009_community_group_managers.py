# Generated for explicit community-group manager assignments.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("messaging", "0008_participant_can_view_history"),
    ]

    operations = [
        migrations.CreateModel(
            name="CommunityGroupManager",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("assigned_by", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="community_group_manager_assignments",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("group", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="managers",
                    to="messaging.communitygroup",
                )),
                ("user", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="managed_community_groups",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=("group", "user"), name="unique_community_group_manager"),
                ],
            },
        ),
    ]
