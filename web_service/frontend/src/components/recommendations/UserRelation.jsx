const RELATION_LABELS = {
  direct: "Прямая связь",
  category_exact: "Одна категория",
  category_hierarchy: "Иерархия категорий",
  shared_pattern: "Общий паттерн",
};

export default function UserRelation({ relation }) {
  return (
    <article className="user-link-card">
      <div className="recommendation-head">
        <div>
          <h4>{relation.target_title}</h4>
          <p className="muted">
            Категория: {relation.target_category || "не указана"} | ASIN:{" "}
            {relation.target_asin || "нет"}
          </p>
        </div>
        <span
          className={`status-badge ${
            relation.relation_kind === "direct" ? "success" : "warning"
          }`}
        >
          {RELATION_LABELS[relation.relation_kind] || "Связь"}
        </span>
      </div>

      <p className="product-meta">Сила связи: {relation.relation_strength}</p>
      <ul className="evidence-list">
        {relation.evidence.map((item) => (
          <li key={`${relation.target_index}-${item}`}>{item}</li>
        ))}
      </ul>
    </article>
  );
}
