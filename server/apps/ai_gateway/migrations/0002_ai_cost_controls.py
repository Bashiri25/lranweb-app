from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("ai_gateway", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="aiprovider",
            name="input_cost_per_million",
            field=models.DecimalField(decimal_places=6, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name="aiprovider",
            name="output_cost_per_million",
            field=models.DecimalField(decimal_places=6, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name="aiusage",
            name="input_tokens",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="aiusage",
            name="output_tokens",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AlterField(
            model_name="aiusage",
            name="estimated_cost",
            field=models.DecimalField(decimal_places=8, default=0, max_digits=14),
        ),
    ]
