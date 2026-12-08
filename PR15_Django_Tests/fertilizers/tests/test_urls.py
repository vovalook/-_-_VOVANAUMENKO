import pytest
from django.urls import reverse


@pytest.mark.parametrize('name,args,path', [
    ('recommendations', [], '/recommendations/'),
    ('recommendation_detail', [7], '/recommendations/7/'),
    ('recommendation_edit', [7], '/recommendations/7/edit/'),
])
def test_named_route(name, args, path):
    assert reverse(name, args=args) == path
