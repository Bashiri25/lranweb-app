from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("messaging", "0006_communitygroup_created_by_communitygroup_description"),
    ]

    operations = [
        migrations.AddField(
            model_name="communitygroup",
            name="show_previous_messages_to_new_members",
            field=models.BooleanField(default=False),
        ),
    ]
