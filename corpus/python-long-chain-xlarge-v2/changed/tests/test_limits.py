from docspace.access.cache import decision_lifetime


def test_member_cache_advice():
    assert decision_lifetime() == 120
