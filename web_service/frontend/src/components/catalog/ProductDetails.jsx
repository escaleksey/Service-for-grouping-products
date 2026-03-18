import RelatedCard from "./RelatedCard";

export default function ProductDetails({ product, loading }) {
  if (loading) {
    return (
      <div className="empty-state">Загрузка информации о товаре...</div>
    );
  }

  if (!product) {
    return (
      <div className="empty-state">
        Выберите товар, чтобы посмотреть его категории и связанные покупки.
      </div>
    );
  }

  return (
    <>
      <div className="details-header">
        <div>
          <h2>{product.title || "Без названия"}</h2>
          <p className="muted">
            ASIN: {product.asin} | Группа:{" "}
            {product.product_group || "не указана"}
          </p>
        </div>
      </div>

      <section>
        <h3>Категории</h3>
        <div className="tag-list">
          {product.categories?.length ? (
            product.categories.map((category) => (
              <span key={`${product.id}-${category.id}`} className="tag">
                {category.leaf_category ||
                  category.main_category ||
                  category.category_path}
              </span>
            ))
          ) : (
            <span className="muted">Категории отсутствуют</span>
          )}
        </div>
      </section>

      <section>
        <h3>Товары, которые часто покупают вместе</h3>
        <div className="related-list">
          {product.related_products?.length ? (
            product.related_products.map((item) => (
              <RelatedCard key={item.id} item={item} />
            ))
          ) : (
            <div className="empty-state">
              Для этого товара пока нет связанных покупок.
            </div>
          )}
        </div>
      </section>
    </>
  );
}
