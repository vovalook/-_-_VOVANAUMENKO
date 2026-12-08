from datetime import timedelta

import pytest
from django.utils import timezone

from fertilizers.models import Fertilizer, FertilizerFlower, Flower


@pytest.fixture
def owner(db, django_user_model):
    return django_user_model.objects.create_user('anna', name='Анна')


@pytest.fixture
def other_user(db, django_user_model):
    return django_user_model.objects.create_user('boris', name='Борис')


@pytest.fixture
def authenticated_client(client, owner):
    client.force_login(owner)
    return client


@pytest.fixture
def flower(db):
    return Flower.objects.create(name='Роза', color='Красный')


@pytest.fixture
def fertilizer(db):
    return Fertilizer.objects.create(
        name='Флора', type='Комплексное', season='Весна',
        dosage='5 мл/л', effect='Цветение', price=300,
    )


@pytest.fixture
def tomorrow():
    return timezone.localdate() + timedelta(days=1)


@pytest.fixture
def recommendation(owner, flower, fertilizer, tomorrow):
    return FertilizerFlower.objects.create(
        author=owner, flower=flower, fertilizer=fertilizer, application_date=tomorrow,
    )


@pytest.fixture
def payload(flower, fertilizer, tomorrow):
    return dict(flower=flower.pk, fertilizer=fertilizer.pk,
                application_date=tomorrow.isoformat(), note='После полива')


@pytest.fixture
def other_recommendation(other_user, fertilizer, flower, tomorrow):
    return FertilizerFlower.objects.create(
        author=other_user, fertilizer=fertilizer, flower=flower,
        application_date=tomorrow + timedelta(days=1),
    )
