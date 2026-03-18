from contextlib import contextmanager

from web_service.backend.repo import catalog_repo
from web_service.backend.service import recommendation_service


def test_detect_category_relation_exact(monkeypatch):
    monkeypatch.setattr(
        catalog_repo,
        "fetch_category_context",
        lambda category: {
            "normalized": category.lower(),
            "lineages": [[category.lower()]],
        },
    )

    relation_kind, evidence, strength = recommendation_service.detect_category_relation(
        "Prayerbooks",
        "Prayerbooks",
    )

    assert relation_kind == "category_exact"
    assert strength == 3
    assert evidence


def test_detect_category_relation_hierarchy(monkeypatch):
    mapping = {
        "Religion & Spirituality": {
            "normalized": "religion & spirituality",
            "lineages": [["books", "religion & spirituality"]],
        },
        "New Testament": {
            "normalized": "new testament",
            "lineages": [["books", "religion & spirituality", "new testament"]],
        },
    }
    monkeypatch.setattr(catalog_repo, "fetch_category_context", lambda category: mapping[category])

    relation_kind, evidence, strength = recommendation_service.detect_category_relation(
        "Religion & Spirituality",
        "New Testament",
    )

    assert relation_kind == "category_hierarchy"
    assert strength == 2
    assert "subcategory" in evidence[0]


def test_fetch_product_match_short_title_skips_partial_lookup(monkeypatch):
    class FakeCursor:
        def __init__(self):
            self.calls = []

        def execute(self, sql, params):
            self.calls.append((sql, params))

        def fetchone(self):
            return None

    fake_cursor = FakeCursor()

    @contextmanager
    def fake_get_cursor():
        yield fake_cursor

    monkeypatch.setattr(catalog_repo, "get_cursor", fake_get_cursor)

    result = catalog_repo.fetch_product_match("1", "Religion & Spirituality")

    assert result is None
    assert len(fake_cursor.calls) == 1


def test_generate_user_recommendations_builds_category_links(monkeypatch):
    category_mapping = {
        "Religion & Spirituality": {
            "normalized": "religion & spirituality",
            "lineages": [["books", "religion & spirituality"]],
        },
        "New Testament": {
            "normalized": "new testament",
            "lineages": [["books", "religion & spirituality", "new testament"]],
        },
        "Prayerbooks": {
            "normalized": "prayerbooks",
            "lineages": [["books", "religion & spirituality", "prayerbooks"]],
        },
    }

    monkeypatch.setattr(catalog_repo, "fetch_product_match", lambda title, category=None: None)
    monkeypatch.setattr(catalog_repo, "fetch_related_asins", lambda product_id: set())
    monkeypatch.setattr(catalog_repo, "fetch_category_context", lambda category: category_mapping[category])

    response = recommendation_service.generate_user_recommendations(
        [
            {"title": "1", "category": "Religion & Spirituality"},
            {"title": "2", "category": "New Testament"},
            {"title": "3", "category": "Prayerbooks"},
            {"title": "11", "category": "Religion & Spirituality"},
            {"title": "22", "category": "Prayerbooks"},
        ],
        limit_per_product=10,
    )

    assert response["unmatched_items"] == 5
    assert response["linked_pairs"] >= 4

    first_item_links = response["items"][0]["related_user_products"]
    linked_titles = {link["target_title"] for link in first_item_links}
    assert "11" in linked_titles
    assert "2" in linked_titles

    prayerbook_links = response["items"][2]["related_user_products"]
    assert any(link["target_title"] == "22" for link in prayerbook_links)
