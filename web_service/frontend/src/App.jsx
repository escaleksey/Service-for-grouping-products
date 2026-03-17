import { useEffect, useState } from "react";

import { apiJsonRequest, apiRequest, buildProductsQuery } from "./api";

const PAGE_SIZE = 12;
const SAMPLE_USER_PRODUCTS = JSON.stringify(
  {
    items: [
      {
        title: "Patterns of Preaching: A Sermon Sampler",
        category: "Religion & Spirituality",
      },
      {
        title: "Life Application Bible Commentary: 1 and 2 Timothy and Titus",
        category: "New Testament",
      },
      {
        title: "Prayers That Avail Much for Business: Executive",
        category: "Prayerbooks",
      },
    ],
    limit_per_product: 4,
  },
  null,
  2,
);

function StatCard({ label, value }) {
  return (
    <div className="stat-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function ProductCard({ product, active, onSelect }) {
  const categories = (product.categories || []).slice(0, 3);

  return (
    <article
      className={`product-card ${active ? "active" : ""}`}
      onClick={() => onSelect(product.id)}
    >
      <h3>{product.title || "Без названия"}</h3>
      <p className="product-meta">
        ASIN: {product.asin} | Группа: {product.product_group || "не указана"}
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

function RelatedCard({ item }) {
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

function ProductDetails({ product, loading }) {
  if (loading) {
    return <div className="empty-state">Загрузка информации о товаре...</div>;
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
            ASIN: {product.asin} | Группа: {product.product_group || "не указана"}
          </p>
        </div>
      </div>

      <section>
        <h3>Категории</h3>
        <div className="tag-list">
          {product.categories?.length ? (
            product.categories.map((category) => (
              <span key={`${product.id}-${category.id}`} className="tag">
                {category.leaf_category || category.main_category || category.category_path}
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

function UserRelation({ relation }) {
  const relationLabels = {
    direct: "Прямая связь",
    category_exact: "Одна категория",
    category_hierarchy: "Иерархия категорий",
    shared_pattern: "Общий паттерн",
  };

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
        <span className={`status-badge ${relation.relation_kind === "direct" ? "success" : "warning"}`}>
          {relationLabels[relation.relation_kind] || "Связь"}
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

function RecommendationResult({ item }) {
  return (
    <article className="recommendation-card">
      <div className="recommendation-head">
        <div>
          <h3>{item.requested_title}</h3>
          <p className="muted">
            Категория пользователя: {item.requested_category || "не указана"}
          </p>
        </div>
        <span className={`status-badge ${item.match_found ? "success" : "warning"}`}>
          {item.match_found ? "Найдено в эталоне" : "Совпадение не найдено"}
        </span>
      </div>

      {item.matched_product ? (
        <div className="matched-product">
          <p className="muted">
            Эталонный товар: {item.matched_product.title} | ASIN: {item.matched_product.asin}
          </p>
          <div className="tag-list">
            {(item.matched_product.categories || []).slice(0, 4).map((category) => (
              <span key={`${item.matched_product.id}-${category}`} className="tag">
                {category}
              </span>
            ))}
          </div>
        </div>
      ) : (
        <p className="empty-state">
          Для этого товара система не нашла достаточно близкое совпадение в наборе Amazon.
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

export default function App() {
  const [stats, setStats] = useState(null);
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [selectedProductId, setSelectedProductId] = useState(null);
  const [selectedProduct, setSelectedProduct] = useState(null);
  const [productsLoading, setProductsLoading] = useState(true);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [error, setError] = useState("");
  const [recommendationInput, setRecommendationInput] = useState(SAMPLE_USER_PRODUCTS);
  const [recommendationResults, setRecommendationResults] = useState([]);
  const [recommendationsLoading, setRecommendationsLoading] = useState(false);
  const [recommendationError, setRecommendationError] = useState("");
  const [recommendationMeta, setRecommendationMeta] = useState({
    linked_pairs: 0,
    unmatched_items: 0,
  });

  useEffect(() => {
    async function loadInitial() {
      try {
        const [statsResponse, categoriesResponse] = await Promise.all([
          apiRequest("/api/stats"),
          apiRequest("/api/categories?limit=100"),
        ]);
        setStats(statsResponse);
        setCategories(categoriesResponse);
      } catch (requestError) {
        setError(`Не удалось загрузить справочные данные: ${requestError.message}`);
      }
    }

    loadInitial();
  }, []);

  useEffect(() => {
    async function loadProducts() {
      setProductsLoading(true);
      setError("");

      try {
        const payload = await apiRequest(
          buildProductsQuery({
            limit: PAGE_SIZE,
            offset,
            query,
            category,
          }),
        );

        setProducts(payload.items);
        setTotal(payload.total);

        if (!payload.items.length) {
          setSelectedProductId(null);
          setSelectedProduct(null);
          return;
        }

        const visibleIds = new Set(payload.items.map((item) => item.id));
        if (!selectedProductId || !visibleIds.has(selectedProductId)) {
          setSelectedProductId(payload.items[0].id);
        }
      } catch (requestError) {
        setProducts([]);
        setTotal(0);
        setSelectedProductId(null);
        setSelectedProduct(null);
        setError(`Не удалось загрузить товары: ${requestError.message}`);
      } finally {
        setProductsLoading(false);
      }
    }

    loadProducts();
  }, [offset, query, category]);

  useEffect(() => {
    if (!selectedProductId) {
      return;
    }

    async function loadProductDetails() {
      setDetailsLoading(true);

      try {
        const payload = await apiRequest(`/api/products/${selectedProductId}`);
        setSelectedProduct(payload);
      } catch (requestError) {
        setSelectedProduct(null);
        setError(`Не удалось загрузить товар: ${requestError.message}`);
      } finally {
        setDetailsLoading(false);
      }
    }

    loadProductDetails();
  }, [selectedProductId]);

  const page = Math.floor(offset / PAGE_SIZE) + 1;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  async function handleRecommendationSubmit() {
    setRecommendationsLoading(true);
    setRecommendationError("");

    try {
      const payload = JSON.parse(recommendationInput);
      const response = await apiJsonRequest("/api/recommendations", payload);
      setRecommendationResults(response.items || []);
      setRecommendationMeta({
        linked_pairs: response.linked_pairs || 0,
        unmatched_items: response.unmatched_items || 0,
      });
    } catch (requestError) {
      const message =
        requestError instanceof SyntaxError
          ? `Ошибка JSON: ${requestError.message}`
          : `Не удалось получить связи: ${requestError.message}`;
      setRecommendationResults([]);
      setRecommendationMeta({ linked_pairs: 0, unmatched_items: 0 });
      setRecommendationError(message);
    } finally {
      setRecommendationsLoading(false);
    }
  }

  return (
    <div className="page-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Product Grouping Service</p>
          <h1>Каталог товаров и анализ совместных покупок</h1>
          <p className="hero-text">
            React-интерфейс показывает товары, категории и рекомендации сопутствующих
            позиций на основе данных из PostgreSQL.
          </p>
        </div>

        <div className="stats-grid">
          <StatCard label="Товаров" value={stats?.products_total ?? "..."} />
          <StatCard label="Категорий" value={stats?.categories_total ?? "..."} />
          <StatCard label="Связей" value={stats?.relations_total ?? "..."} />
        </div>
      </header>

      <section className="panel upload-panel">
        <div className="panel-head">
          <div>
            <h2>Связи между товарами пользователя</h2>
            <p className="hero-text compact">
              Загрузите JSON со своими товарами и категориями. Backend сопоставит их с
              эталонным набором Amazon и найдёт связи именно между товарами из вашего
              списка на основе статистики совместных покупок.
            </p>
          </div>
          <div className="action-row">
            <button
              className="ghost-button"
              onClick={() => setRecommendationInput(SAMPLE_USER_PRODUCTS)}
            >
              Подставить пример
            </button>
            <button onClick={handleRecommendationSubmit}>
              {recommendationsLoading ? "Анализ..." : "Построить связи"}
            </button>
          </div>
        </div>

        <label>
          Пользовательские данные
          <textarea
            className="data-input"
            value={recommendationInput}
            onChange={(event) => setRecommendationInput(event.target.value)}
            spellCheck="false"
          />
        </label>

        <div className="stats-inline">
          <span>Найдено пар связей: {recommendationMeta.linked_pairs}</span>
          <span>Не сопоставлено с Amazon: {recommendationMeta.unmatched_items}</span>
        </div>

        {recommendationError ? <p className="error-text">{recommendationError}</p> : null}

        <div className="recommendation-list">
          {recommendationResults.length ? (
            recommendationResults.map((item) => (
              <RecommendationResult key={`${item.input_index}-${item.requested_title}`} item={item} />
            ))
          ) : (
            <div className="empty-state">
              Здесь появится тот же список ваших товаров, дополненный выявленными связями
              совместного размещения или продажи.
            </div>
          )}
        </div>
      </section>

      <main className="layout">
        <section className="panel">
          <div className="panel-head">
            <h2>Фильтры и поиск</h2>
            <button
              className="ghost-button"
              onClick={() => {
                setQuery("");
                setCategory("");
                setOffset(0);
              }}
            >
              Сбросить
            </button>
          </div>

          <div className="controls">
            <label>
              Поиск по названию или ASIN
              <input
                type="text"
                placeholder="Например, Harry Potter или B000..."
                value={query}
                onChange={(event) => {
                  setQuery(event.target.value);
                  setOffset(0);
                }}
              />
            </label>

            <label>
              Категория
              <select
                value={category}
                onChange={(event) => {
                  setCategory(event.target.value);
                  setOffset(0);
                }}
              >
                <option value="">Все категории</option>
                {categories.map((item) => {
                  const optionValue =
                    item.leaf_category || item.main_category || item.category_path;
                  return (
                    <option key={item.id} value={optionValue}>
                      {optionValue} ({item.product_count})
                    </option>
                  );
                })}
              </select>
            </label>
          </div>

          <div className="results-meta">
            <span>
              {productsLoading ? "Загрузка товаров..." : `Найдено товаров: ${total}`}
            </span>
            {error ? <span className="error-text">{error}</span> : null}
          </div>

          <div className="product-list">
            {!productsLoading && !products.length ? (
              <div className="empty-state">По этим фильтрам ничего не найдено.</div>
            ) : null}

            {products.map((product) => (
              <ProductCard
                key={product.id}
                product={product}
                active={product.id === selectedProductId}
                onSelect={setSelectedProductId}
              />
            ))}
          </div>

          <div className="pagination">
            <button
              className="ghost-button"
              disabled={offset === 0}
              onClick={() => setOffset((current) => Math.max(0, current - PAGE_SIZE))}
            >
              Назад
            </button>
            <span>{`Страница ${page} из ${pages}`}</span>
            <button
              className="ghost-button"
              disabled={offset + PAGE_SIZE >= total}
              onClick={() => setOffset((current) => current + PAGE_SIZE)}
            >
              Вперёд
            </button>
          </div>
        </section>

        <aside className="panel details-panel">
          <ProductDetails product={selectedProduct} loading={detailsLoading} />
        </aside>
      </main>
    </div>
  );
}
