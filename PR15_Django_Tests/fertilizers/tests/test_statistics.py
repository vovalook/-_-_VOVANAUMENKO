from django.urls import reverse

from fertilizers.models import FertilizerFlower


def test_status_counts(authenticated_client, flower, fertilizer, tomorrow, owner):
    for status in FertilizerFlower.Status.values:
        FertilizerFlower.objects.create(
            flower=flower, fertilizer=fertilizer, application_date=tomorrow,
            author=owner, status=status,
        )
    response = authenticated_client.get(reverse('statistics'))
    assert response.status_code == 200
    summary = response.context['by_flower'].get(pk=flower.pk)
    assert (summary.total, summary.active, summary.completed, summary.cancelled) == (3, 1, 1, 1)
