from ..repo import catalog_repo


def detect_category_relation(
    left_category: str | None,
    right_category: str | None,
) -> tuple[str | None, list[str], int]:
    left_context = catalog_repo.fetch_category_context(left_category)
    right_context = catalog_repo.fetch_category_context(right_category)

    left_normalized = left_context["normalized"]
    right_normalized = right_context["normalized"]

    if not left_normalized or not right_normalized:
        return None, [], 0

    if left_normalized == right_normalized:
        return (
            "category_exact",
            [f"Оба товара относятся к категории {left_category}"],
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
                    [f"Категория {right_category} является подкатегорией {left_category}"],
                    2,
                )

            return (
                "category_hierarchy",
                [f"Категория {left_category} является подкатегорией {right_category}"],
                2,
            )

    return None, [], 0


def generate_user_recommendations(items: list[dict], limit_per_product: int) -> dict:
    recommendations = []

    for index, item in enumerate(items):
        matched_product = catalog_repo.fetch_product_match(
            item["title"],
            item.get("category"),
        )
        related_asins = (
            catalog_repo.fetch_related_asins(matched_product["id"])
            if matched_product
            else set()
        )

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

            left_to_right = bool(
                left_match and right_match and right_match["asin"] in left_related_asins
            )
            right_to_left = bool(
                right_match and left_match and left_match["asin"] in right_related_asins
            )
            shared_related = sorted(
                left_related_asins.intersection(right_related_asins)
            )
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
                    f"{left_item['requested_title']} связан с {right_item['requested_title']} по данным совместных покупок Amazon"
                )
                resolved_relation_kind = "direct"
                strength += 2

            if right_to_left:
                evidence.append(
                    f"{right_item['requested_title']} связан с {left_item['requested_title']} по данным совместных покупок Amazon"
                )
                resolved_relation_kind = "direct"
                strength += 2

            if shared_related:
                evidence.append(
                    f"Общие сопутствующие товары Amazon: {min(len(shared_related), limit_per_product)}"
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
