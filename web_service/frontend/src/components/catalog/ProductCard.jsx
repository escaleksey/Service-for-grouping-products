export default function ProductCard({ product, active, onSelect }) {
  const categories = (product.categories || []).slice(0, 3);

  return (
    <article
      className={`product-card ${active ? "active" : ""}`}
      onClick={() => onSelect(product.id)}
    >
      <h3>{product.title || "Без названия"}</h3>
      <p className="product-meta">
        ASIN: {product.asin} | Группа:{" "}
        {product.product_group || "не указана"}
      </p>
      <p className="product-meta">
        SalesRank: {product.salesrank ?? "нет данных"} | Связанных товаров:{" "}
        {product.related_count}
      </p>
      <div className="tag-list">
        {categories.length ? (
          categories.map((item) => (
            <span key={`${product.id}-${item}`} className="tag">
              {item}
            </span>
          ))
        ) : (
          <span className="muted">Категории не указаны</span>
        )}
      </div>
    </article>
  );
}
