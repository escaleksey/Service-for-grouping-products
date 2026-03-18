import { useEffect, useState } from "react";

import { apiRequest, buildProductsQuery } from "../api";

const PAGE_SIZE = 12;

export function useCatalog() {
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
        setError(
          `Не удалось загрузить справочные данные: ${requestError.message}`,
        );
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

  function updateQuery(value) {
    setQuery(value);
    setOffset(0);
  }

  function updateCategory(value) {
    setCategory(value);
    setOffset(0);
  }

  function resetFilters() {
    setQuery("");
    setCategory("");
    setOffset(0);
  }

  function goToPreviousPage() {
    setOffset((current) => Math.max(0, current - PAGE_SIZE));
  }

  function goToNextPage() {
    setOffset((current) => current + PAGE_SIZE);
  }

  const page = Math.floor(offset / PAGE_SIZE) + 1;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return {
    stats,
    categories,
    products,
    total,
    query,
    category,
    selectedProductId,
    selectedProduct,
    productsLoading,
    detailsLoading,
    error,
    page,
    pages,
    canGoPrevious: offset > 0,
    canGoNext: offset + PAGE_SIZE < total,
    updateQuery,
    updateCategory,
    resetFilters,
    selectProduct: setSelectedProductId,
    goToPreviousPage,
    goToNextPage,
  };
}
