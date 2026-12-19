from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("learners", "0002_person_email_person_pickup_address_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="person",
            name="self_reported_licence_status",
            field=models.CharField(
                choices=[
                    ("unknown", "Unknown"),
                    ("none", "No licence"),
                    ("learners", "Learner's licence"),
                    ("full", "Full driving licence"),
                ],
                default="unknown",
                max_length=8,
            ),
        ),
    ]
