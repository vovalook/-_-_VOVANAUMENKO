def test_saved_relations(recommendation, flower, fertilizer, owner):
    recommendation.refresh_from_db()
    assert recommendation.author == owner
    assert list(fertilizer.flowers.all()) == [flower]
    assert recommendation.status == 'active'
    assert str(recommendation) == 'Флора — Роза'
    assert fertilizer.is_budget
