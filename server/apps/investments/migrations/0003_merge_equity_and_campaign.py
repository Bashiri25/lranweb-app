# Merge the parallel investment workflow migrations.
from django.db import migrations

class Migration(migrations.Migration):
    dependencies = [
        ("investments", "0002_equity_transfer"),
        ("investments", "0002_investmentcampaign_investmentproposalevent"),
    ]
    operations = []
