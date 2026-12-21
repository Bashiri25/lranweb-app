from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0026_platform_equity_ledger_history"),
    ]

    operations = [
        migrations.RenameIndex(
            model_name="platformadmingrant",
            old_name="marketplace_user_id_6af1bd_idx",
            new_name="marketplace_user_id_f23864_idx",
        ),
        migrations.RenameIndex(
            model_name="platformchangerequest",
            old_name="marketplace_catega_6c1a8b_idx",
            new_name="marketplace_categor_4da1ea_idx",
        ),
        migrations.RenameIndex(
            model_name="storediscountcode",
            old_name="marketplace_seller_56d3a2_idx",
            new_name="marketplace_seller__df1777_idx",
        ),
        migrations.RenameIndex(
            model_name="storediscountredemption",
            old_name="marketplace_discount_8a3c7b_idx",
            new_name="marketplace_discoun_81e9d6_idx",
        ),
    ]
