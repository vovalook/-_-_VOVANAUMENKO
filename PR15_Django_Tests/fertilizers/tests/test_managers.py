import pytest

from fertilizers.models import FertilizerFlower


@pytest.mark.parametrize('status', ['active', 'completed', 'cancelled'])
def test_status_filter(status, fertilizer, flower, tomorrow):
    records = {
        value: FertilizerFlower.objects.create(
            fertilizer=fertilizer, flower=flower,
            application_date=tomorrow, status=value,
        )
        for value in FertilizerFlower.Status.values
    }
    queryset = getattr(FertilizerFlower.objects, status)()
    assert list(queryset) == [records[status]]


def test_for_date(recommendation, other_recommendation, tomorrow):
    undated = FertilizerFlower.objects.create(
        flower=recommendation.flower, fertilizer=recommendation.fertilizer,
    )
    assert set(FertilizerFlower.objects.for_date(tomorrow)) == {recommendation, undated}
