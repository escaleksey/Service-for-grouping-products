from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import FRONTEND_DIR, settings
from .repository import (
    build_catalog_stats,
    fetch_categories,
    fetch_product,
    fetch_products,
    fetch_related_products,
    generate_user_recommendations,
)
from .schemas import (
    ApiInfo,
    CategorySummary,
    ProductDetails,
    ProductListResponse,
    RecommendationRequest,
    RecommendationResponse,
)


app = FastAPI(
    title="Product Grouping Service",
    description="API для просмотра товаров, категорий и связанных совместных покупок.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api", response_model=ApiInfo)
def api_info():
    return {
        "name": "Product Grouping Service API",
        "description": "Backend для каталога товаров и анализа совместных покупок.",
        "endpoints": {
            "health": "/api/health",
            "stats": "/api/stats",
            "products": "/api/products",
            "product_details": "/api/products/{product_id}",
            "related_products": "/api/products/{product_id}/related",
            "categories": "/api/categories",
            "recommendations": "/api/recommendations",
        },
    }


@app.get("/api/health")
def healthcheck():
    return {"status": "ok"}


@app.get("/api/stats")
def stats():
    return build_catalog_stats()


@app.get("/api/categories", response_model=list[CategorySummary])
def categories(
    q: str | None = Query(default=None, description="Поиск по названию категории"),
    limit: int = Query(default=100, ge=1, le=500),
):
    return fetch_categories(limit=limit, query=q)


@app.get("/api/products", response_model=ProductListResponse)
def products(
    q: str | None = Query(default=None, description="Поиск по названию товара или ASIN"),
    category: str | None = Query(default=None, description="Фильтр по категории"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    items, total = fetch_products(limit=limit, offset=offset, query=q, category=category)
    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@app.get("/api/products/{product_id}", response_model=ProductDetails)
def product_details(product_id: int):
    product = fetch_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")

    product["related_products"] = fetch_related_products(product_id)
    return product


@app.get("/api/products/{product_id}/related")
def product_related(
    product_id: int,
    limit: int = Query(default=12, ge=1, le=50),
):
    product = fetch_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Товар не найден")
    return fetch_related_products(product_id, limit=limit)


@app.post("/api/recommendations", response_model=RecommendationResponse)
def recommendations(payload: RecommendationRequest):
    return generate_user_recommendations(
        [item.model_dump() for item in payload.items],
        payload.limit_per_product,
    )


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
def index():
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend не найден")
    return FileResponse(index_file)


@app.get("/{full_path:path}", include_in_schema=False)
def frontend_routes(full_path: str):
    requested = FRONTEND_DIR / full_path
    frontend_root = Path(FRONTEND_DIR).resolve()
    requested_path = requested.resolve()

    if requested.is_file() and str(requested_path).startswith(str(frontend_root)):
        return FileResponse(requested)

    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    raise HTTPException(status_code=404, detail="Ресурс не найден")
