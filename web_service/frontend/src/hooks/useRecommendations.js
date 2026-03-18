import { useState } from "react";

import { apiJsonRequest } from "../api";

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

  return {
    recommendationInput,
    recommendationResults,
    recommendationMeta,
    recommendationsLoading,
    recommendationError,
    setRecommendationInput,
    restoreSampleInput,
    submitRecommendations,
  };
}
