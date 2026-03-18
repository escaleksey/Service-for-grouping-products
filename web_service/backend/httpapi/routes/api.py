import json

from fastapi import APIRouter, HTTPException, Query, Response

from ...dto.schemas import (
    ApiInfo,
    CategorySummary,
    ProductDetails,
    ProductListResponse,
    RecommendationRequest,
    RecommendationResponse,
)
from ...service import catalog_service, recommendation_service
from ...service.exceptions import ProductNotFoundError


router = APIRouter()


def _build_recommendation_payload(payload: RecommendationRequest) -> dict:
    return recommendation_service.generate_user_recommendations(
        [item.model_dump() for item in payload.items],
        payload.limit_per_product,
    )


@router.get("/api", response_model=ApiInfo)
def api_info():
    return {
        "name": "Product Grouping Service API",
        "description": "Backend for the product catalog and recommendation analysis.",
        "endpoints": {
            "health": "/api/health",
            "stats": "/api/stats",
            "products": "/api/products",
            "product_details": "/api/products/{product_id}",
            "related_products": "/api/products/{product_id}/related",
            "categories": "/api/categories",
            "recommendations": "/api/recommendations",
            "recommendations_export": "/api/recommendations/export",
        },
    }


@router.get("/api/health")
def healthcheck():
    return {"status": "ok"}


@router.get("/api/stats")
def stats():
    return catalog_service.get_catalog_stats()


@router.get("/api/categories", response_model=list[CategorySummary])
def categories(
    q: str | None = Query(default=None, description="Search categories"),
    limit: int = Query(default=100, ge=1, le=500),
):
    return catalog_service.get_categories(limit=limit, query=q)


@router.get("/api/products", response_model=ProductListResponse)
def products(
    q: str | None = Query(default=None, description="Search products by title or ASIN"),
    category: str | None = Query(default=None, description="Filter by category"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return catalog_service.get_product_list(
        limit=limit,
        offset=offset,
        query=q,
        category=category,
    )


@router.get("/api/products/{product_id}", response_model=ProductDetails)
def product_details(product_id: int):
    try:
        return catalog_service.get_product_details(product_id)
    except ProductNotFoundError as error:
        raise HTTPException(status_code=404, detail="Product not found") from error


@router.get("/api/products/{product_id}/related")
def product_related(
    product_id: int,
    limit: int = Query(default=12, ge=1, le=50),
):
    try:
        return catalog_service.get_related_products(product_id, limit=limit)
    except ProductNotFoundError as error:
        raise HTTPException(status_code=404, detail="Product not found") from error


@router.post("/api/recommendations", response_model=RecommendationResponse)
def recommendations(payload: RecommendationRequest):
    return _build_recommendation_payload(payload)


@router.post("/api/recommendations/export")
def export_recommendations(payload: RecommendationRequest):
    content = json.dumps(
        _build_recommendation_payload(payload),
        ensure_ascii=False,
        indent=2,
    )
    headers = {
        "Content-Disposition": 'attachment; filename="recommendations.json"',
    }
    return Response(content=content, media_type="application/json", headers=headers)
