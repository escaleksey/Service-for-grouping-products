from ..repo import catalog_repo
from .exceptions import ProductNotFoundError


def get_catalog_stats() -> dict:
    return catalog_repo.build_catalog_stats()


def get_categories(limit: int = 100, query: str | None = None) -> list[dict]:
    return catalog_repo.fetch_categories(limit=limit, query=query)


def get_product_list(
    limit: int = 20,
    offset: int = 0,
    query: str | None = None,
    category: str | None = None,
) -> dict:
    items, total = catalog_repo.fetch_products(
        limit=limit,
        offset=offset,
        query=query,
        category=category,
    )
    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


def get_product_details(product_id: int) -> dict:
    product = catalog_repo.fetch_product(product_id)
    if not product:
        raise ProductNotFoundError("Product not found")

    product["related_products"] = catalog_repo.fetch_related_products(product_id)
    return product


def get_related_products(product_id: int, limit: int = 12) -> list[dict]:
    product = catalog_repo.fetch_product(product_id)
    if not product:
        raise ProductNotFoundError("Product not found")

    return catalog_repo.fetch_related_products(product_id, limit=limit)
