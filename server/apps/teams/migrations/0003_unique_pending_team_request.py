# Add one-pending-request-per-employee invariant.
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("teams", "0002_team_request")]
    operations = [
        migrations.AddConstraint(
            model_name="teamrequest",
            constraint=models.UniqueConstraint(fields=("team", "requester"), condition=models.Q(status="pending"),
                                                name="unique_pending_team_requester"),
        ),
    ]
