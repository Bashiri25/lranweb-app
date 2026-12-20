from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0011_team_milestones"),
    ]

    operations = [
        migrations.AddField(
            model_name="teamtask",
            name="blocked_by",
            field=models.ManyToManyField(blank=True, related_name="blocks", to="teams.teamtask"),
        ),
    ]
