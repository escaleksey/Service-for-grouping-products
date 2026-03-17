from .db import get_cursor


def _normalize_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    return normalized or None


def _extract_category_lineage(category_path: str | None) -> list[str]:
    if not category_path:
        return []

    parts = []
    for raw_part in category_path.split("|"):
        raw_part = raw_part.strip()
        if not raw_part:
            continue

        if "[" in raw_part and raw_part.endswith("]"):
            raw_part = raw_part.rsplit("[", 1)[0].strip()

        normalized = _normalize_text(raw_part)
        if normalized:
            parts.append(normalized)

    return parts


def _build_category_filter(alias: str = "p") -> str:
    return f"""
        EXISTS (
            SELECT 1
            FROM product_categories pc2
            JOIN categories c2 ON c2.id = pc2.category_id
            WHERE pc2.product_id = {alias}.id
              AND (
                c2.main_category ILIKE %s OR
                c2.sub_category ILIKE %s OR
                c2.leaf_category ILIKE %s OR
                c2.category_path ILIKE %s
              )
        )
    """


def _product_summary_select(where_clause: str, order_clause: str) -> str:
    return f"""
        SELECT
            p.id,
            p.asin,
            p.title,
            p.product_group,
            p.salesrank,
            COALESCE(
                ARRAY_REMOVE(ARRAY_AGG(DISTINCT c.leaf_category), NULL),
                '{{}}'
            ) AS categories
        FROM products p
        LEFT JOIN product_categories pc ON pc.product_id = p.id
        LEFT JOIN categories c ON c.id = pc.category_id
        {where_clause}
        GROUP BY p.id
        {order_clause}
        LIMIT 1
    """


def fetch_categories(limit: int = 100, query: str | None = None) -> list[dict]:
    filters = []
    params: list[object] = []

    if query:
        filters.append(
            """
            (
                c.main_category ILIKE %s OR
                c.sub_category ILIKE %s OR
                c.leaf_category ILIKE %s OR
                c.category_path ILIKE %s
            )
            """
        )
        pattern = f"%{query}%"
        params.extend([pattern, pattern, pattern, pattern])

    where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""
    params.append(limit)

    sql = f"""
        SELECT
            c.id,
            c.category_path,
            c.main_category,
            c.sub_category,
            c.leaf_category,
            COUNT(pc.product_id)::int AS product_count
        FROM categories c
        LEFT JOIN product_categories pc ON pc.category_id = c.id
        {where_clause}
        GROUP BY c.id
        ORDER BY product_count DESC, c.main_category NULLS LAST, c.leaf_category NULLS LAST
        LIMIT %s
    """

    with get_cursor() as cursor:
        cursor.execute(sql, params)
        return list(cursor.fetchall())


def fetch_products(
    limit: int = 20,
    offset: int = 0,
    query: str | None = None,
    category: str | None = None,
) -> tuple[list[dict], int]:
    filters = []
    params: list[object] = []

    if query:
        filters.append("(p.title ILIKE %s OR p.asin ILIKE %s)")
        pattern = f"%{query}%"
        params.extend([pattern, pattern])

    if category:
        filters.append(_build_category_filter("p"))
        pattern = f"%{category}%"
        params.extend([pattern, pattern, pattern, pattern])

    where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

    total_sql = f"SELECT COUNT(*)::int AS total FROM products p {where_clause}"
    items_sql = f"""
        SELECT
            p.id,
            p.asin,
            p.title,
            p.product_group,
            p.salesrank,
            COALESCE(
                ARRAY_REMOVE(ARRAY_AGG(DISTINCT c.leaf_category), NULL),
                '{{}}'
            ) AS categories,
            COUNT(DISTINCT pl.similar_product_asin)::int AS related_count
        FROM products p
        LEFT JOIN product_categories pc ON pc.product_id = p.id
        LEFT JOIN categories c ON c.id = pc.category_id
        LEFT JOIN product_links pl ON pl.product_id = p.id
        {where_clause}
        GROUP BY p.id
        ORDER BY p.salesrank NULLS LAST, p.title NULLS LAST, p.id
        LIMIT %s OFFSET %s
    """

    with get_cursor() as cursor:
        cursor.execute(total_sql, params)
        total = cursor.fetchone()["total"]

        cursor.execute(items_sql, [*params, limit, offset])
        items = list(cursor.fetchall())

    return items, total


def fetch_product(product_id: int) -> dict | None:
    sql = """
        SELECT
            p.id,
            p.asin,
            p.title,
            p.product_group,
            p.salesrank,
            COALESCE(
                JSONB_AGG(
                    DISTINCT JSONB_BUILD_OBJECT(
                        'id', c.id,
                        'category_path', c.category_path,
                        'main_category', c.main_category,
                        'sub_category', c.sub_category,
                        'leaf_category', c.leaf_category
                    )
                ) FILTER (WHERE c.id IS NOT NULL),
                '[]'::jsonb
            ) AS categories,
            COUNT(DISTINCT pl.similar_product_asin)::int AS related_count
        FROM products p
        LEFT JOIN product_categories pc ON pc.product_id = p.id
        LEFT JOIN categories c ON c.id = pc.category_id
        LEFT JOIN product_links pl ON pl.product_id = p.id
        WHERE p.id = %s
        GROUP BY p.id
    """

    with get_cursor() as cursor:
        cursor.execute(sql, (product_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def fetch_related_products(product_id: int, limit: int = 12) -> list[dict]:
    sql = """
        SELECT
            p2.id,
            p2.asin,
            p2.title,
            p2.product_group,
            p2.salesrank,
            COUNT(*)::int AS relation_strength,
            COALESCE(
                ARRAY_REMOVE(ARRAY_AGG(DISTINCT c2.leaf_category), NULL),
                '{}'
            ) AS related_categories
        FROM product_links pl
        JOIN products p1 ON p1.id = pl.product_id
        JOIN products p2 ON p2.asin = pl.similar_product_asin
        LEFT JOIN product_categories pc2 ON pc2.product_id = p2.id
        LEFT JOIN categories c2 ON c2.id = pc2.category_id
        WHERE p1.id = %s
        GROUP BY p2.id
        ORDER BY relation_strength DESC, p2.salesrank NULLS LAST, p2.title NULLS LAST
        LIMIT %s
    """

    with get_cursor() as cursor:
        cursor.execute(sql, (product_id, limit))
        items = list(cursor.fetchall())

    related = []
    for item in items:
        categories = item.pop("related_categories", []) or []
        related.append(
            {
                **item,
                "shared_categories": categories,
            }
        )
    return related


def fetch_related_asins(product_id: int) -> set[str]:
    sql = """
        SELECT similar_product_asin
        FROM product_links
        WHERE product_id = %s
    """

    with get_cursor() as cursor:
        cursor.execute(sql, (product_id,))
        return {row["similar_product_asin"] for row in cursor.fetchall()}


def fetch_category_context(category: str | None, limit: int = 100) -> dict:
    normalized_category = _normalize_text(category)
    if not normalized_category:
        return {"normalized": None, "lineages": []}

    pattern = f"%{category.strip()}%"
    sql = """
        SELECT category_path
        FROM categories
        WHERE
            main_category ILIKE %s OR
            sub_category ILIKE %s OR
            leaf_category ILIKE %s OR
            category_path ILIKE %s
        ORDER BY category_path
        LIMIT %s
    """

    with get_cursor() as cursor:
        cursor.execute(sql, (pattern, pattern, pattern, pattern, limit))
        rows = cursor.fetchall()

    seen = set()
    lineages = []
    for row in rows:
        lineage = _extract_category_lineage(row["category_path"])
        if normalized_category not in lineage:
            continue

        key = tuple(lineage)
        if key in seen:
            continue

        seen.add(key)
        lineages.append(lineage)

    return {"normalized": normalized_category, "lineages": lineages}


def detect_category_relation(left_category: str | None, right_category: str | None) -> tuple[str | None, list[str], int]:
    left_context = fetch_category_context(left_category)
    right_context = fetch_category_context(right_category)

    left_normalized = left_context["normalized"]
    right_normalized = right_context["normalized"]

    if not left_normalized or not right_normalized:
        return None, [], 0

    if left_normalized == right_normalized:
        return (
            "category_exact",
            [f"Both items belong to category {left_category}"],
            3,
        )

    for lineage in [*left_context["lineages"], *right_context["lineages"]]:
        if left_normalized in lineage and right_normalized in lineage:
            left_index = lineage.index(left_normalized)
            right_index = lineage.index(right_normalized)

            if left_index == right_index:
                continue

            if left_index < right_index:
                return (
                    "category_hierarchy",
                    [f"Category {right_category} is a subcategory of {left_category}"],
                    2,
                )

            return (
                "category_hierarchy",
                [f"Category {left_category} is a subcategory of {right_category}"],
                2,
            )

    return None, [], 0


def build_catalog_stats() -> dict:
    sql = """
        SELECT
            (SELECT COUNT(*)::int FROM products) AS products_total,
            (SELECT COUNT(*)::int FROM categories) AS categories_total,
            (SELECT COUNT(*)::int FROM product_links) AS relations_total
    """

    with get_cursor() as cursor:
        cursor.execute(sql)
        return dict(cursor.fetchone())


def fetch_product_match(title: str, category: str | None = None) -> dict | None:
    normalized_title = title.strip()
    normalized_category = category.strip() if category else None

    if not normalized_title:
        return None

    category_clause = _build_category_filter("p")
    category_pattern = f"%{normalized_category}%" if normalized_category else None
    category_params = (
        [category_pattern, category_pattern, category_pattern, category_pattern]
        if category_pattern
        else []
    )

    exact_where = "WHERE (LOWER(p.title) = LOWER(%s) OR LOWER(p.asin) = LOWER(%s))"
    partial_where = "WHERE (p.title ILIKE %s OR p.asin ILIKE %s)"

    if category_params:
        exact_where = f"{exact_where} AND {category_clause}"
        partial_where = f"{partial_where} AND {category_clause}"

    token_clauses = []
    token_params: list[object] = []
    for token in normalized_title.split():
        cleaned_token = token.strip(" ,.;:-_()[]{}\"'")
        if len(cleaned_token) >= 4:
            token_clauses.append("p.title ILIKE %s")
            token_params.append(f"%{cleaned_token}%")

    queries: list[tuple[str, list[object]]] = [
        (
            _product_summary_select(
                exact_where,
                "ORDER BY p.salesrank NULLS LAST, p.title NULLS LAST, p.id",
            ),
            [normalized_title, normalized_title, *category_params],
        ),
    ]

    if len(normalized_title) >= 3:
        queries.append(
            (
                _product_summary_select(
                    partial_where,
                    """
                    ORDER BY
                        CASE WHEN LOWER(p.title) = LOWER(%s) THEN 0 ELSE 1 END,
                        p.salesrank NULLS LAST,
                        p.title NULLS LAST,
                        p.id
                    """,
                ),
                [f"%{normalized_title}%", f"%{normalized_title}%", *category_params, normalized_title],
            )
        )

    if token_clauses:
        token_where = f"WHERE ({' OR '.join(token_clauses)})"
        if category_params:
            token_where = f"{token_where} AND {category_clause}"

        queries.append(
            (
                _product_summary_select(
                    token_where,
                    "ORDER BY p.salesrank NULLS LAST, p.title NULLS LAST, p.id",
                ),
                [*token_params, *category_params],
            )
        )

    with get_cursor() as cursor:
        for sql, params in queries:
            cursor.execute(sql, params)
            row = cursor.fetchone()
            if row:
                return dict(row)

    return None


def generate_user_recommendations(items: list[dict], limit_per_product: int) -> dict:
    recommendations = []

    for index, item in enumerate(items):
        matched_product = fetch_product_match(item["title"], item.get("category"))
        related_asins = fetch_related_asins(matched_product["id"]) if matched_product else set()

        recommendations.append(
            {
                "input_index": index,
                "requested_title": item["title"],
                "requested_category": item.get("category"),
                "matched_product": matched_product,
                "match_found": matched_product is not None,
                "related_user_products": [],
                "_related_asins": related_asins,
            }
        )

    linked_pairs = 0

    for left_index, left_item in enumerate(recommendations):
        left_match = left_item["matched_product"]

        for right_index in range(left_index + 1, len(recommendations)):
            right_item = recommendations[right_index]
            right_match = right_item["matched_product"]

            left_related_asins = left_item["_related_asins"]
            right_related_asins = right_item["_related_asins"]

            left_to_right = bool(left_match and right_match and right_match["asin"] in left_related_asins)
            right_to_left = bool(right_match and left_match and left_match["asin"] in right_related_asins)
            shared_related = sorted(left_related_asins.intersection(right_related_asins))
            relation_kind, category_evidence, category_strength = detect_category_relation(
                left_item["requested_category"],
                right_item["requested_category"],
            )

            if not left_to_right and not right_to_left and not shared_related and not relation_kind:
                continue

            linked_pairs += 1

            evidence = [*category_evidence]
            resolved_relation_kind = relation_kind or "shared_pattern"
            strength = category_strength + min(len(shared_related), limit_per_product)

            if left_to_right:
                evidence.append(
                    f"{left_item['requested_title']} is linked with {right_item['requested_title']} in Amazon co-purchase"
                )
                resolved_relation_kind = "direct"
                strength += 2

            if right_to_left:
                evidence.append(
                    f"{right_item['requested_title']} is linked with {left_item['requested_title']} in Amazon co-purchase"
                )
                resolved_relation_kind = "direct"
                strength += 2

            if shared_related:
                evidence.append(
                    f"Shared Amazon companion items: {min(len(shared_related), limit_per_product)}"
                )

            link_to_right = {
                "target_index": right_item["input_index"],
                "target_title": right_item["requested_title"],
                "target_category": right_item["requested_category"],
                "target_asin": right_match["asin"] if right_match else None,
                "relation_strength": strength,
                "relation_kind": resolved_relation_kind,
                "evidence": evidence,
            }
            link_to_left = {
                "target_index": left_item["input_index"],
                "target_title": left_item["requested_title"],
                "target_category": left_item["requested_category"],
                "target_asin": left_match["asin"] if left_match else None,
                "relation_strength": strength,
                "relation_kind": resolved_relation_kind,
                "evidence": evidence,
            }

            left_item["related_user_products"].append(link_to_right)
            right_item["related_user_products"].append(link_to_left)

    for item in recommendations:
        item["related_user_products"].sort(
            key=lambda relation: (-relation["relation_strength"], relation["target_title"])
        )
        item.pop("_related_asins", None)

    unmatched_items = sum(1 for item in recommendations if not item["match_found"])
    return {
        "items": recommendations,
        "linked_pairs": linked_pairs,
        "unmatched_items": unmatched_items,
    }
