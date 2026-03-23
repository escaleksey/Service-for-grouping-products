import { useState } from "react";

import { apiDownloadJson, apiJsonRequest } from "../api";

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

export function useRecommendations() {
  const [recommendationInput, setRecommendationInput] =
    useState(SAMPLE_USER_PRODUCTS);
  const [recommendationResults, setRecommendationResults] = useState([]);
  const [recommendationsLoading, setRecommendationsLoading] = useState(false);
  const [recommendationsExportLoading, setRecommendationsExportLoading] =
    useState(false);
  const [recommendationError, setRecommendationError] = useState("");
  const [recommendationMeta, setRecommendationMeta] = useState({
    linked_pairs: 0,
    unmatched_items: 0,
  });

  async function submitRecommendations() {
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

  function restoreSampleInput() {
    setRecommendationInput(SAMPLE_USER_PRODUCTS);
  }

  async function importRecommendationsFile(file) {
    if (!file) {
      return;
    }

    setRecommendationError("");

    try {
      const fileContent = await file.text();
      const payload = JSON.parse(fileContent);

      setRecommendationInput(JSON.stringify(payload, null, 2));
    } catch (requestError) {
      setRecommendationError(`Ошибка чтения JSON-файла: ${requestError.message}`);
    }
  }

  async function exportRecommendations() {
    setRecommendationsExportLoading(true);
    setRecommendationError("");

    try {
      const payload = JSON.parse(recommendationInput);
      const { blob, filename } = await apiDownloadJson(
        "/api/recommendations/export",
        payload,
      );
      const downloadUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = downloadUrl;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(downloadUrl);
    } catch (requestError) {
      const message =
        requestError instanceof SyntaxError
          ? `Ошибка JSON: ${requestError.message}`
          : `Не удалось экспортировать JSON: ${requestError.message}`;

      setRecommendationError(message);
    } finally {
      setRecommendationsExportLoading(false);
    }
  }

  return {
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
  };
}
