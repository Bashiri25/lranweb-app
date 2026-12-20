from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0015_store_memberships_and_access_audit"),
        ("marketplace", "0010_discount_code_exhaustion_uniqueness"),
    ]

    operations = []
