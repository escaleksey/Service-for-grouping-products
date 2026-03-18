const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

export async function apiRequest(path) {
  const response = await fetch(`${API_BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json();
}

export async function apiJsonRequest(path, payload) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  return response.json();
}

export async function apiDownloadJson(path, payload) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  const blob = await response.blob();
  const contentDisposition = response.headers.get("Content-Disposition") || "";
  const match = contentDisposition.match(/filename="?([^"]+)"?/i);

  return {
    blob,
    filename: match?.[1] || "recommendations.json",
  };
}

export function buildProductsQuery({ limit, offset, query, category }) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });

  if (query) {
    params.set("q", query);
  }

  if (category) {
    params.set("category", category);
  }

  return `/api/products?${params.toString()}`;
}
