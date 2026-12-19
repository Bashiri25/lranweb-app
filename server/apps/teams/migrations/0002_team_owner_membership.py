from django.db import migrations


def add_team_owners(apps, schema_editor):
    Team = apps.get_model("teams", "Team")
    TeamMembership = apps.get_model("teams", "TeamMembership")
    db_alias = schema_editor.connection.alias
    memberships = [
        TeamMembership(team_id=team.pk, user_id=team.owner_id, role="owner")
        for team in Team.objects.using(db_alias).all().iterator()
    ]
    TeamMembership.objects.using(db_alias).bulk_create(
        memberships,
        ignore_conflicts=True,
        batch_size=500,
    )


class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_team_owners, migrations.RunPython.noop),
    ]
