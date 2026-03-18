from ..db import get_cursor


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
                [
                    f"%{normalized_title}%",
                    f"%{normalized_title}%",
                    *category_params,
                    normalized_title,
                ],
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
