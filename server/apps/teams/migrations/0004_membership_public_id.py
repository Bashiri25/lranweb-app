# Add public identifiers to team memberships.
import uuid
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("teams", "0003_unique_pending_team_request")]
    operations = [
        migrations.AddField(
            model_name="teammembership",
            name="public_id",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
    ]
