from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from fertilizers.models import Fertilizer, FertilizerFlower, Flower


DEMO_FLOWER = 'Гербера (демо)'
DEMO_DATE = date(2026, 11, 15)


class Command(BaseCommand):
    help = 'Добавляет демонстрационный цветок и рекомендации для проверки ПР10.'

    @transaction.atomic
    def handle(self, *args, **options):
        status = FertilizerFlower.Status
        statuses = {
            'Флора Рост': status.ACTIVE,
            'Бутон Плюс': status.CANCELLED,
            'Калий Баланс': status.COMPLETED,
            'Лист Сила': status.ACTIVE,
            'Корень Актив': status.COMPLETED,
        }
        fertilizers = Fertilizer.objects.in_bulk(statuses, field_name='name')
        missing = statuses.keys() - fertilizers.keys()
        if missing:
            raise CommandError(f'В каталоге нет удобрений: {", ".join(sorted(missing))}.')
        flower, _ = Flower.objects.get_or_create(name=DEMO_FLOWER, defaults={'color': 'Розовый'})
        created = 0
        for name, value in statuses.items():
            existing = FertilizerFlower.objects.filter(
                flower=flower,
                fertilizer=fertilizers[name],
                application_date=DEMO_DATE,
            )
            if not existing.exists():
                existing.create(flower=flower, fertilizer=fertilizers[name],
                                application_date=DEMO_DATE, status=value)
                created += 1
        self.stdout.write(
            self.style.SUCCESS(f'{flower.name}, {DEMO_DATE:%d.%m.%Y}. Добавлено рекомендаций: {created}.')
        )
