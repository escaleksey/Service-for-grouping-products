import ProductCard from "./ProductCard";

export default function CatalogBrowser({
  categories,
  products,
  total,
  query,
  category,
  selectedProductId,
  productsLoading,
  error,
  page,
  pages,
  canGoPrevious,
  canGoNext,
  updateQuery,
  updateCategory,
  resetFilters,
  selectProduct,
  goToPreviousPage,
  goToNextPage,
}) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Фильтры и поиск</h2>
        <button className="ghost-button" onClick={resetFilters}>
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
            onChange={(event) => updateQuery(event.target.value)}
          />
        </label>

        <label>
          Категория
          <select
            value={category}
            onChange={(event) => updateCategory(event.target.value)}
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
          {productsLoading
            ? "Загрузка товаров..."
            : `Найдено товаров: ${total}`}
        </span>
        {error ? <span className="error-text">{error}</span> : null}
      </div>

      <div className="product-list">
        {!productsLoading && !products.length ? (
          <div className="empty-state">
            По этим фильтрам ничего не найдено.
          </div>
        ) : null}

        {products.map((product) => (
          <ProductCard
            key={product.id}
            product={product}
            active={product.id === selectedProductId}
            onSelect={selectProduct}
          />
        ))}
      </div>

      <div className="pagination">
        <button
          className="ghost-button"
          disabled={!canGoPrevious}
          onClick={goToPreviousPage}
        >
          Назад
        </button>
        <span>{`Страница ${page} из ${pages}`}</span>
        <button
          className="ghost-button"
          disabled={!canGoNext}
          onClick={goToNextPage}
        >
          Вперед
        </button>
      </div>
    </section>
  );
}
