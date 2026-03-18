export default function RelatedCard({ item }) {
  return (
    <article className="related-card">
      <h3>{item.title || "Без названия"}</h3>
      <p className="muted">
        ASIN: {item.asin} | Сила связи: {item.relation_strength}
      </p>
      <p className="muted">
        Группа: {item.product_group || "не указана"} | SalesRank:{" "}
        {item.salesrank ?? "нет данных"}
      </p>
      <div className="tag-list">
        {(item.shared_categories || []).slice(0, 4).map((category) => (
          <span key={`${item.id}-${category}`} className="tag">
            {category}
          </span>
        ))}
      </div>
    </article>
  );
}
