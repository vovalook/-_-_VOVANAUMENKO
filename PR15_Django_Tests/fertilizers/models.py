from django.conf import settings
from django.db import models
from django.db.models import Case, Value, When
from django.urls import reverse
from django.utils.text import slugify
from unidecode import unidecode

from .querysets import FertilizerFlowerManager
from .validators import validate_image_size


class Flower(models.Model):
    """Цветок из справочника ПР5–ПР7."""

    name = models.CharField('Название', max_length=100, unique=True)
    color = models.CharField('Цвет', max_length=50)

    class Meta:
        ordering = ['name']
        verbose_name = 'Цветок'
        verbose_name_plural = 'Цветы'

    def __str__(self):
        return self.name


class Fertilizer(models.Model):
    """Подкормка, информация о которой отображается в каталоге."""

    name = models.CharField('Название', max_length=120, unique=True)
    slug = models.SlugField('Адрес карточки', max_length=140, unique=True, editable=False)
    type = models.CharField('Тип', max_length=70)
    season = models.CharField('Сезон', max_length=100)
    dosage = models.CharField('Дозировка', max_length=130)
    effect = models.TextField('Эффект')
    image = models.ImageField(
        'Изображение', upload_to='fertilizers/', blank=True, validators=[validate_image_size],
    )
    price = models.PositiveIntegerField('Цена, руб.')
    is_budget = models.GeneratedField(
        expression=Case(
            When(price__lte=300, then=Value(True)),
            default=Value(False),
            output_field=models.BooleanField(),
        ),
        output_field=models.BooleanField(),
        db_persist=True,
        verbose_name='До 300 ₽ включительно',
    )
    flowers = models.ManyToManyField(
        Flower, through='FertilizerFlower', related_name='fertilizers',
        verbose_name='Подходящие цветы',
    )

    class Meta:
        ordering = ['name']
        verbose_name = 'Удобрение'
        verbose_name_plural = 'Удобрения'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(unidecode(self.name))[:120].strip('-') or 'udobrenie'
            if base.isdecimal():
                base = f'udobrenie-{base}'
            existing = type(self).objects.exclude(pk=self.pk)
            self.slug = base
            suffix = 2
            while existing.filter(slug=self.slug).exists():
                self.slug = f'{base}-{suffix}'
                suffix += 1
            if kwargs.get('update_fields') is not None:
                kwargs['update_fields'] = {*kwargs['update_fields'], 'slug'}
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('detail_slug', kwargs={'slug': self.slug})


class FertilizerFlower(models.Model):
    """Рекомендация по применению удобрения для конкретного цветка."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Действует'
        CANCELLED = 'cancelled', 'Отменена'
        COMPLETED = 'completed', 'Завершена'

    fertilizer = models.ForeignKey(
        Fertilizer, on_delete=models.CASCADE, related_name='compatibilities',
        verbose_name='Удобрение',
    )
    flower = models.ForeignKey(
        Flower, on_delete=models.CASCADE, related_name='fertilizer_links',
        verbose_name='Цветок',
    )
    status = models.CharField(
        'Статус', max_length=10, choices=Status.choices, default=Status.ACTIVE, db_index=True,
    )
    application_date = models.DateField('Дата применения', null=True, blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, editable=False, verbose_name='Автор',
    )
    note = models.CharField('Комментарий', max_length=300, blank=True)

    objects = FertilizerFlowerManager()

    class Meta:
        permissions = [('cancel_fertilizerflower', 'Может отменять любые рекомендации')]
        constraints = [
            models.UniqueConstraint(
                fields=['fertilizer', 'flower'],
                condition=models.Q(application_date__isnull=True),
                name='unique_undated_recommendation',
            ),
            models.UniqueConstraint(
                fields=['fertilizer', 'flower', 'application_date'],
                condition=models.Q(status='active', application_date__isnull=False),
                name='unique_active_dated_recommendation',
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=['active', 'cancelled', 'completed']),
                name='valid_recommendation_status',
            ),
        ]
        verbose_name = 'Рекомендация по подкормке'
        verbose_name_plural = 'Рекомендации по подкормке'

    def __str__(self):
        return f'{self.fertilizer} — {self.flower}'

    def cancel(self):
        changed = type(self).objects.active().filter(pk=self.pk).update(status=self.Status.CANCELLED)
        if changed:
            self.status = self.Status.CANCELLED
        return bool(changed)
