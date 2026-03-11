from typing import Any

from pydantic import BaseModel, Field


class CategorySummary(BaseModel):
    id: int
    category_path: str
    main_category: str | None = None
    sub_category: str | None = None
    leaf_category: str | None = None
    product_count: int = 0


class ProductCategory(BaseModel):
    id: int
    category_path: str
    main_category: str | None = None
    sub_category: str | None = None
    leaf_category: str | None = None


class RelatedProduct(BaseModel):
    id: int
    asin: str
    title: str | None = None
    product_group: str | None = None
    salesrank: int | None = None
    relation_strength: int = 0
    shared_categories: list[str] = Field(default_factory=list)


class ProductSummary(BaseModel):
    id: int
    asin: str
    title: str | None = None
    product_group: str | None = None
    salesrank: int | None = None
    categories: list[str] = Field(default_factory=list)
    related_count: int = 0


class ProductDetails(BaseModel):
    id: int
    asin: str
    title: str | None = None
    product_group: str | None = None
    salesrank: int | None = None
    categories: list[ProductCategory] = Field(default_factory=list)
    related_count: int = 0
    related_products: list[RelatedProduct] = Field(default_factory=list)


class ProductListResponse(BaseModel):
    items: list[ProductSummary]
    total: int
    limit: int
    offset: int


class UserProductInput(BaseModel):
    title: str
    category: str | None = None


class RecommendationMatch(BaseModel):
    id: int
    asin: str
    title: str | None = None
    product_group: str | None = None
    salesrank: int | None = None
    categories: list[str] = Field(default_factory=list)


class RelatedUserProductLink(BaseModel):
    target_index: int
    target_title: str
    target_category: str | None = None
    target_asin: str | None = None
    relation_strength: int
    relation_kind: str
    evidence: list[str] = Field(default_factory=list)


class UserProductRecommendation(BaseModel):
    input_index: int
    requested_title: str
    requested_category: str | None = None
    matched_product: RecommendationMatch | None = None
    match_found: bool = False
    related_user_products: list[RelatedUserProductLink] = Field(default_factory=list)


class RecommendationRequest(BaseModel):
    items: list[UserProductInput] = Field(min_length=1)
    limit_per_product: int = Field(default=5, ge=1, le=20)


class RecommendationResponse(BaseModel):
    items: list[UserProductRecommendation]
    linked_pairs: int = 0
    unmatched_items: int = 0


class ApiInfo(BaseModel):
    name: str
    description: str
    endpoints: dict[str, Any]
