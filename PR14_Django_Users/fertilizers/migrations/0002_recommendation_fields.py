from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('fertilizers', '0001_initial')]

    operations = [
        migrations.AddField(
            model_name='fertilizerflower',
            name='status',
            field=models.CharField(max_length=10, null=True),
        ),
        migrations.AddField(
            model_name='fertilizerflower',
            name='application_date',
            field=models.DateField('Дата применения', null=True, blank=True),
        ),
        migrations.AddField(
            model_name='fertilizer',
            name='slug',
            field=models.SlugField('Адрес карточки', max_length=140, editable=False, null=True),
        ),
    ]
