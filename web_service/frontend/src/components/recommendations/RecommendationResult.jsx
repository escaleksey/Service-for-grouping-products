import UserRelation from "./UserRelation";

function getMatchStatus(item) {
  if (item.match_found) {
    return {
      badgeClass: "success",
      badgeLabel: "Найдено в Amazon",
      description:
        "Для этого товара найдено эталонное совпадение в наборе Amazon.",
    };
  }

  if (item.related_user_products.length) {
    return {
      badgeClass: "warning",
      badgeLabel: "Связи найдены без связи с Amazon",
      description:
        "Точного совпадения в Amazon не найдено, но связи с другими товарами построены по категориям или общим паттернам.",
    };
  }

  return {
    badgeClass: "warning",
    badgeLabel: "Совпадение не найдено",
    description:
      "Для этого товара система не нашла достаточно близкое совпадение в наборе Amazon и не обнаружила дополнительных связей внутри вашего списка.",
  };
}

export default function RecommendationResult({ item }) {
  const status = getMatchStatus(item);

  return (
    <article className="recommendation-card">
      <div className="recommendation-head">
        <div>
          <h3>{item.requested_title}</h3>
          <p className="muted">
            Категория пользователя: {item.requested_category || "не указана"}
          </p>
        </div>
        <span className={`status-badge ${status.badgeClass}`}>
          {status.badgeLabel}
        </span>
      </div>

      {item.matched_product ? (
        <div className="matched-product">
          <p className="muted">
            Эталонный товар Amazon: {item.matched_product.title} | ASIN:{" "}
            {item.matched_product.asin}
          </p>
          <div className="tag-list">
            {(item.matched_product.categories || [])
              .slice(0, 4)
              .map((category) => (
                <span
                  key={`${item.matched_product.id}-${category}`}
                  className="tag"
                >
                  {category}
                </span>
              ))}
          </div>
        </div>
      ) : (
        <p className="empty-state">{status.description}</p>
      )}

      <div className="related-list">
        {item.related_user_products.length ? (
          item.related_user_products.map((relation) => (
            <UserRelation
              key={`${item.input_index}-${relation.target_index}-${relation.relation_kind}`}
              relation={relation}
            />
          ))
        ) : (
          <div className="empty-state">
            Связи с другими товарами из вашего списка не обнаружены.
          </div>
        )}
      </div>
    </article>
  );
}
