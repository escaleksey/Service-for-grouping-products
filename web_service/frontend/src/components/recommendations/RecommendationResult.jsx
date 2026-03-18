import UserRelation from "./UserRelation";

export default function RecommendationResult({ item }) {
  return (
    <article className="recommendation-card">
      <div className="recommendation-head">
        <div>
          <h3>{item.requested_title}</h3>
          <p className="muted">
            Категория пользователя:{" "}
            {item.requested_category || "не указана"}
          </p>
        </div>
        <span
          className={`status-badge ${item.match_found ? "success" : "warning"}`}
        >
          {item.match_found
            ? "Найдено в эталоне"
            : "Совпадение не найдено"}
        </span>
      </div>

      {item.matched_product ? (
        <div className="matched-product">
          <p className="muted">
            Эталонный товар: {item.matched_product.title} | ASIN:{" "}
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
        <p className="empty-state">
          Для этого товара система не нашла достаточно близкое совпадение в
          наборе Amazon.
        </p>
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
