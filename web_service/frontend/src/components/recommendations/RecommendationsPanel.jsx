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
  exportRecommendations,
  submitRecommendations,
}) {
  return (
    <section className="panel upload-panel">
      <div className="panel-head">
        <div>
          <h2>Связи между товарами пользователя</h2>
          <p className="hero-text compact">
            Загрузите JSON со своими товарами и категориями. Backend сопоставит
            их с эталонным набором Amazon и найдёт связи именно между товарами
            из вашего списка на основе статистики совместных покупок.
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
            Здесь появится список ваших товаров, дополненный выявленными
            связями совместного размещения или продажи.
          </div>
        )}
      </div>
    </section>
  );
}
