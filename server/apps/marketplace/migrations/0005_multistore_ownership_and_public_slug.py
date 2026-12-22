from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings
from django.utils.text import slugify


def populate_store_slugs(apps, schema_editor):
    SellerProfile = apps.get_model("marketplace", "SellerProfile")
    used = set()
    for store in SellerProfile.objects.all().order_by("pk").iterator():
        base = slugify(store.store_name, allow_unicode=True) or "store"
        candidate = base[:150]
        if candidate in used:
            candidate = f"{base[:140]}-{store.pk}"
        suffix = 1
        while candidate in used:
            suffix += 1
            candidate = f"{base[:140]}-{store.pk}-{suffix}"
        store.slug = candidate
        store.save(update_fields=["slug"])
        used.add(candidate)


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0004_discount_percent_limit"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="sellerprofile",
            name="user",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="seller_profiles",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="sellerprofile",
            name="slug",
            field=models.SlugField(allow_unicode=True, blank=True, db_index=False, default="", max_length=180),
            preserve_default=False,
        ),
        migrations.RunPython(populate_store_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="sellerprofile",
            name="slug",
            field=models.SlugField(allow_unicode=True, blank=True, db_index=False, max_length=180, unique=True),
        ),
    ]
