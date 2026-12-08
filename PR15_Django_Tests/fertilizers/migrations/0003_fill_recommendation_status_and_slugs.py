from django.db import migrations
from django.utils.text import slugify
from unidecode import unidecode


def fill_existing_rows(apps, schema_editor):
    db = schema_editor.connection.alias
    recommendation = apps.get_model('fertilizers', 'FertilizerFlower')
    fertilizer = apps.get_model('fertilizers', 'Fertilizer')
    # В ПР9 все записанные пары были действующими рекомендациями.
    recommendation.objects.using(db).filter(status__isnull=True).update(status='active')
    items = fertilizer.objects.using(db)
    used = set(items.exclude(slug__isnull=True).values_list('slug', flat=True))
    for pk, name in items.filter(slug__isnull=True).order_by('pk').values_list('pk', 'name'):
        base = slugify(unidecode(name))[:120].strip('-') or 'udobrenie'
        if base.isdecimal():
            base = f'udobrenie-{base}'
        slug = base
        suffix = 2
        while slug in used:
            slug = f'{base}-{suffix}'
            suffix += 1
        items.filter(pk=pk).update(slug=slug)
        used.add(slug)


class Migration(migrations.Migration):
    dependencies = [('fertilizers', '0002_recommendation_fields')]

    operations = [migrations.RunPython(fill_existing_rows, migrations.RunPython.noop)]
