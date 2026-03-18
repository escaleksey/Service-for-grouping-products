from fastapi.testclient import TestClient

from web_service.backend import app as app_module
from web_service.backend.httpapi.routes import api as api_routes
from web_service.backend.service.exceptions import ProductNotFoundError


client = TestClient(app_module.app)


def test_api_info_exposes_recommendations_endpoint():
    response = client.get("/api")

    assert response.status_code == 200
    payload = response.json()
    assert payload["endpoints"]["recommendations"] == "/api/recommendations"
    assert payload["endpoints"]["recommendations_export"] == "/api/recommendations/export"


def test_products_endpoint_returns_service_payload(monkeypatch):
    captured = {}

    def fake_get_product_list(limit, offset, query, category):
        captured["args"] = {
            "limit": limit,
            "offset": offset,
            "query": query,
            "category": category,
        }
        return {
            "items": [
                {
                    "id": 1,
                    "asin": "ASIN-1",
                    "title": "Demo product",
                    "product_group": "Book",
                    "salesrank": 10,
                    "categories": ["Demo"],
                    "related_count": 2,
                }
            ],
            "total": 1,
            "limit": limit,
            "offset": offset,
        }

    monkeypatch.setattr(api_routes.catalog_service, "get_product_list", fake_get_product_list)

    response = client.get("/api/products?q=demo&category=Books&limit=5&offset=10")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "id": 1,
                "asin": "ASIN-1",
                "title": "Demo product",
                "product_group": "Book",
                "salesrank": 10,
                "categories": ["Demo"],
                "related_count": 2,
            }
        ],
        "total": 1,
        "limit": 5,
        "offset": 10,
    }
    assert captured["args"] == {
        "limit": 5,
        "offset": 10,
        "query": "demo",
        "category": "Books",
    }


def test_product_details_returns_404_when_product_missing(monkeypatch):
    def fake_get_product_details(product_id):
        raise ProductNotFoundError("Product not found")

    monkeypatch.setattr(api_routes.catalog_service, "get_product_details", fake_get_product_details)

    response = client.get("/api/products/999")

    assert response.status_code == 404


def test_product_details_returns_related_products(monkeypatch):
    monkeypatch.setattr(
        api_routes.catalog_service,
        "get_product_details",
        lambda product_id: {
            "id": product_id,
            "asin": "ASIN-1",
            "title": "Demo product",
            "product_group": "Book",
            "salesrank": 10,
            "categories": [],
            "related_count": 1,
            "related_products": [
                {
                    "id": 2,
                    "asin": "ASIN-2",
                    "title": "Related product",
                    "product_group": "Book",
                    "salesrank": 20,
                    "relation_strength": 3,
                    "shared_categories": ["Demo"],
                }
            ],
        },
    )

    response = client.get("/api/products/1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == 1
    assert payload["related_products"][0]["asin"] == "ASIN-2"


def test_recommendations_endpoint_returns_service_response(monkeypatch):
    monkeypatch.setattr(
        api_routes.recommendation_service,
        "generate_user_recommendations",
        lambda items, limit_per_product: {
            "items": [
                {
                    "input_index": 0,
                    "requested_title": items[0]["title"],
                    "requested_category": items[0]["category"],
                    "matched_product": None,
                    "match_found": False,
                    "related_user_products": [],
                }
            ],
            "linked_pairs": 0,
            "unmatched_items": 1,
        },
    )

    response = client.post(
        "/api/recommendations",
        json={
            "items": [{"title": "Custom product", "category": "Books"}],
            "limit_per_product": 5,
        },
    )

    assert response.status_code == 200
    assert response.json()["unmatched_items"] == 1
    assert response.json()["items"][0]["requested_title"] == "Custom product"


def test_recommendations_export_returns_json_attachment(monkeypatch):
    monkeypatch.setattr(
        api_routes.recommendation_service,
        "generate_user_recommendations",
        lambda items, limit_per_product: {
            "items": [
                {
                    "input_index": 0,
                    "requested_title": items[0]["title"],
                    "requested_category": items[0]["category"],
                    "matched_product": None,
                    "match_found": False,
                    "related_user_products": [],
                }
            ],
            "linked_pairs": 0,
            "unmatched_items": 1,
        },
    )

    response = client.post(
        "/api/recommendations/export",
        json={
            "items": [{"title": "Custom product", "category": "Books"}],
            "limit_per_product": 5,
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert "attachment; filename=\"recommendations.json\"" in response.headers["content-disposition"]
    assert response.json()["items"][0]["requested_title"] == "Custom product"
