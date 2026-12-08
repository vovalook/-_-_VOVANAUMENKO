import pytest
from django.urls import reverse

from fertilizers.models import FertilizerFlower


@pytest.mark.parametrize('route,method', [
    ('recommendation_detail', 'get'), ('recommendation_edit', 'get'),
    ('recommendation_edit', 'post'), ('recommendation_cancel', 'post'),
])
def test_foreign_record(client, other_user, recommendation, payload, route, method):
    client.force_login(other_user)
    original = FertilizerFlower.objects.values().get(pk=recommendation.pk)
    url = reverse(route, args=[recommendation.pk])
    response = getattr(client, method)(url, {**payload, 'note': 'Новая заметка'})
    assert response.status_code == 404
    assert FertilizerFlower.objects.values().get(pk=recommendation.pk) == original


def test_guest_profile(client):
    url = reverse('profile')
    response = client.get(url)
    assert response.status_code == 302
    assert response.url == reverse('login') + '?next=' + url
