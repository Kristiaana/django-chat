from django.db import migrations


def add_rooms(apps, schema_editor):
    Room = apps.get_model('chat', 'Room')
    for name, slug in [('vispārīgi', 'visparigi'), ('mācības', 'macibas'), ('projektu-idejas', 'projektu-idejas')]:
        Room.objects.get_or_create(slug=slug, defaults={'name': name})


class Migration(migrations.Migration):
    dependencies = [('chat', '0001_initial')]

    operations = [migrations.RunPython(add_rooms, migrations.RunPython.noop)]
