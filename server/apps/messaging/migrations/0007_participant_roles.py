from django.db import migrations, models

def promote_group_creators(apps, schema_editor):
    CommunityGroup = apps.get_model("messaging", "CommunityGroup")
    Participant = apps.get_model("messaging", "Participant")
    for group in CommunityGroup.objects.exclude(created_by__isnull=True).iterator():
        Participant.objects.filter(
            conversation_id=group.conversation_id, user_id=group.created_by_id
        ).update(role="admin")

class Migration(migrations.Migration):
    dependencies = [("messaging", "0006_communitygroup_created_by_communitygroup_description")]
    operations = [
        migrations.AddField(
            model_name="participant", name="role",
            field=models.CharField(choices=[("member", "عضو"), ("moderator", "ناظر"), ("admin", "مدیر")], default="member", max_length=12),
        ),
        migrations.RunPython(promote_group_creators, migrations.RunPython.noop),
    ]
