from datetime import timedelta

import pytest
from django.urls import reverse

from fertilizers.models import FertilizerFlower


def test_owned_list(authenticated_client, recommendation, other_user):
    FertilizerFlower.objects.create(
        flower=recommendation.flower, fertilizer=recommendation.fertilizer,
        author=other_user, application_date=recommendation.application_date + timedelta(days=1),
    )
    response = authenticated_client.get(reverse('recommendations'))
    assert response.status_code == 200
    rows = response.context['page_obj'].object_list
    assert [row['pk'] for row in rows] == [recommendation.pk]


def test_owner_edit(authenticated_client, recommendation, payload, tomorrow, owner):
    new_date = tomorrow + timedelta(days=2)
    url = reverse('recommendation_edit', args=[recommendation.pk])
    count = FertilizerFlower.objects.count()
    response = authenticated_client.post(url, {**payload, 'application_date': new_date})
    assert response.url == reverse('recommendation_detail', args=[recommendation.pk])
    recommendation.refresh_from_db()
    assert recommendation.application_date == new_date
    assert recommendation.author == owner
    assert FertilizerFlower.objects.count() == count


@pytest.mark.parametrize('method,initial,http,expected', [
    ('get', 'active', 405, 'active'),
    ('post', 'active', 302, 'cancelled'),
    ('post', 'cancelled', 302, 'cancelled'),
    ('post', 'completed', 302, 'completed'),
])
def test_cancel(authenticated_client, recommendation, method, initial, http, expected):
    recommendation.status = initial
    recommendation.save(update_fields=['status'])
    url = reverse('recommendation_cancel', args=[recommendation.pk])
    response = getattr(authenticated_client, method)(url)
    assert response.status_code == http
    recommendation.refresh_from_db()
    assert recommendation.status == expected


def test_second_owner_list(client, recommendation, other_recommendation):
    client.force_login(other_recommendation.author)
    response = client.get(reverse('recommendations'))
    assert response.status_code == 200
    assert [row['pk'] for row in response.context['page_obj']] == [other_recommendation.pk]


def test_detail(authenticated_client, recommendation, other_recommendation):
    def detail(pk):
        return authenticated_client.get(reverse('recommendation_detail', args=[pk]))

    response = detail(recommendation.pk)
    assert response.status_code == 200
    assert response.context['recommendation'] == recommendation
    assert recommendation.flower.name in response.content.decode()
    assert detail(other_recommendation.pk).status_code == 404
    assert detail(max(recommendation.pk, other_recommendation.pk) + 1).status_code == 404


def test_guest_detail(client, recommendation):
    url = reverse('recommendation_detail', args=[recommendation.pk])
    response = client.get(url)
    assert response.status_code == 302
    assert response.url == reverse('login') + '?next=' + url
