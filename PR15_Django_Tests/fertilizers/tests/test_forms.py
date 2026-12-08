from datetime import timedelta

import pytest
from django.utils import timezone

from fertilizers.forms import RecommendationForm


def test_valid_form(payload, tomorrow):
    form = RecommendationForm(payload)
    assert form.is_valid(), form.errors
    assert form.cleaned_data['application_date'] == tomorrow


@pytest.mark.parametrize('date_kind,code', [
    ('empty', 'required'), ('past', 'past_date'), ('invalid', 'invalid'),
])
def test_invalid_date(payload, date_kind, code):
    dates = {'empty': '', 'invalid': '31/99/2026',
             'past': timezone.localdate() - timedelta(days=1)}
    form = RecommendationForm({**payload, 'application_date': dates[date_kind]})
    assert not form.is_valid()
    assert form.has_error('application_date', code)


def test_conflict_only_for_another_record(payload, recommendation):
    duplicate = RecommendationForm(payload)
    assert not duplicate.is_valid()
    assert duplicate.has_error('__all__', 'active_duplicate')
    assert RecommendationForm(payload, instance=recommendation).is_valid()


def test_cancelled_date_available(payload, recommendation):
    recommendation.cancel()
    form = RecommendationForm(payload)
    assert form.is_valid(), form.errors
