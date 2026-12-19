from django.db import migrations

from learning.catalog import initial_skills


def seed(apps, schema_editor):
    skill = apps.get_model("learning", "Skill")
    skill.objects.using(schema_editor.connection.alias).bulk_create(initial_skills(skill))


class Migration(migrations.Migration):
    dependencies = [("learning", "0001_initial")]
    operations = [migrations.RunPython(seed)]
