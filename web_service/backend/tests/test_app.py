from fastapi.testclient import TestClient

from web_service.backend import app as app_module
from web_service.backend.httpapi.routes import api as api_routes
from web_service.backend.service.exceptions import ProductNotFoundError


client = TestClient(app_module.app)


def test_api_info_exposes_recommendations_endpoint():
    # Тест проверяет, что базовый endpoint /api доступен
    # и содержит информацию о доступных маршрутах

    response = client.get("/api")

    assert response.status_code == 200
    payload = response.json()

    assert payload["endpoints"]["recommendations"] == "/api/recommendations"


def test_products_endpoint_returns_repository_payload(monkeypatch):
    # Тест проверяет корректность работы endpoint /api/products
    # и то, что он использует данные из слоя репозитория

    captured = {}

    # Подменяем функцию получения товаров,
    # чтобы изолировать тест от реальной базы данных
    def fake_fetch_products(limit, offset, query, category):
        captured["args"] = {
            "limit": limit,
            "offset": offset,
            "query": query,
            "category": category,
        }
        return (
            [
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
            1,
        )

    monkeypatch.setattr(app_module, "fetch_products", fake_fetch_products)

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

    # Проверяем, что параметры запроса корректно передались в репозиторий
    assert captured["args"] == {
        "limit": 5,
        "offset": 10,
        "query": "demo",
        "category": "Books",
    }


def test_product_details_returns_404_when_product_missing(monkeypatch):
    # Тест проверяет обработку ситуации,
    # когда запрашиваемый товар не найден в базе
    monkeypatch.setattr(app_module, "fetch_product", lambda product_id: None)

    response = client.get("/api/products/999")

    assert response.status_code == 404


def test_product_details_returns_related_products(monkeypatch):
    # Тест проверяет, что endpoint деталей товара
    # возвращает информацию о связанных (сопутствующих) товарах

    monkeypatch.setattr(
        app_module,
        "fetch_product",
        lambda product_id: {
            "id": product_id,
            "asin": "ASIN-1",
            "title": "Demo product",
            "product_group": "Book",
            "salesrank": 10,
            "categories": [],
            "related_count": 1,
        },
    )

    monkeypatch.setattr(
        app_module,
        "fetch_related_products",
        lambda product_id, limit=12: [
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
    )

    response = client.get("/api/products/1")

    assert response.status_code == 200
    payload = response.json()

    assert payload["id"] == 1

    assert payload["related_products"][0]["asin"] == "ASIN-2"


def test_recommendations_endpoint_returns_service_response(monkeypatch):
    # Тест проверяет работу endpoint рекомендаций /api/recommendations
    # и корректность обработки пользовательских данных

    monkeypatch.setattr(
        app_module,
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