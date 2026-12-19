from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("finance", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="charge",
            name="kind",
            field=models.CharField(
                max_length=16,
                choices=[
                    ("licence_service", "Licence service"),
                    ("government_fee", "Government fee"),
                    ("extra_lesson", "Extra lesson"),
                ],
            ),
        ),
    ]
