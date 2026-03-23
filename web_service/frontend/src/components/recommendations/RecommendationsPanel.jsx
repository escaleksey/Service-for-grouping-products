import RecommendationResult from "./RecommendationResult";

export default function RecommendationsPanel({
  recommendationInput,
  recommendationResults,
  recommendationMeta,
  recommendationsLoading,
  recommendationsExportLoading,
  recommendationError,
  setRecommendationInput,
  restoreSampleInput,
  importRecommendationsFile,
  exportRecommendations,
  submitRecommendations,
}) {
  return (
    <section className="panel upload-panel">
      <div className="panel-head">
        <div>
          <h2>Связи между товарами пользователя</h2>
          <p className="hero-text compact">
            Загрузите JSON-файл со своими товарами и категориями или
            отредактируйте содержимое вручную. Система сопоставит их с
            эталонным набором Amazon и найдёт связи между товарами из вашего
            списка.
          </p>
        </div>
        <div className="action-row">
          <button className="ghost-button" onClick={restoreSampleInput}>
            Подставить пример
          </button>
          <button
            className="ghost-button"
            onClick={exportRecommendations}
            disabled={recommendationsExportLoading}
          >
            {recommendationsExportLoading ? "Экспорт..." : "Экспорт JSON"}
          </button>
          <button onClick={submitRecommendations}>
            {recommendationsLoading ? "Анализ..." : "Построить связи"}
          </button>
        </div>
      </div>

      <label>
        Загрузить JSON-файл
        <input
          type="file"
          accept=".json,application/json"
          onChange={(event) =>
            importRecommendationsFile(event.target.files?.[0] || null)
          }
        />
        <p className="input-hint">
          После загрузки содержимое файла появится ниже и его можно будет
          отредактировать перед отправкой.
        </p>
      </label>

      <label>
        Данные запроса
        <textarea
          className="data-input"
          value={recommendationInput}
          onChange={(event) => setRecommendationInput(event.target.value)}
          spellCheck="false"
        />
      </label>

      <div className="stats-inline">
        <span>Найдено пар связей: {recommendationMeta.linked_pairs}</span>
        <span>
          Не сопоставлено с Amazon: {recommendationMeta.unmatched_items}
        </span>
      </div>

      {recommendationError ? (
        <p className="error-text">{recommendationError}</p>
      ) : null}

      <div className="recommendation-list">
        {recommendationResults.length ? (
          recommendationResults.map((item) => (
            <RecommendationResult
              key={`${item.input_index}-${item.requested_title}`}
              item={item}
            />
          ))
        ) : (
          <div className="empty-state">
            Здесь появится список ваших товаров, дополненный найденными
            связями.
          </div>
        )}
      </div>
    </section>
  );
}
