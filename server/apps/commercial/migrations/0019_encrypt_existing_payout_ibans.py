import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import migrations, models


def encrypt_existing_ibans(apps, schema_editor):
    Payout = apps.get_model("commercial", "ManagerCommissionPayoutRequest")
    configured = getattr(settings, "PAYOUT_ENCRYPTION_KEY", "")
    if configured:
        key = configured.encode("ascii")
    else:
        digest = hashlib.sha256((settings.SECRET_KEY + "|payout-iban-v1").encode("utf-8")).digest()
        key = base64.urlsafe_b64encode(digest)
    cipher = Fernet(key)
    for row in Payout.objects.exclude(destination_iban="").iterator():
        value = row.destination_iban
        try:
            cipher.decrypt(value.encode("ascii"))
            continue
        except (InvalidToken, ValueError, UnicodeEncodeError):
            row.destination_iban = cipher.encrypt(value.replace(" ", "").upper().encode("utf-8")).decode("ascii")
            row.save(update_fields=["destination_iban"])


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0018_employee_salary_owner_allocations"),
    ]

    operations = [
        migrations.AlterField(
            model_name="managercommissionpayoutrequest",
            name="destination_iban",
            field=models.CharField(max_length=512),
        ),
        migrations.RunPython(encrypt_existing_ibans, migrations.RunPython.noop),
    ]
