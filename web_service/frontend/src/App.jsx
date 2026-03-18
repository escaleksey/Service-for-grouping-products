import HeroSection from "./components/HeroSection";
import CatalogBrowser from "./components/catalog/CatalogBrowser";
import ProductDetails from "./components/catalog/ProductDetails";
import RecommendationsPanel from "./components/recommendations/RecommendationsPanel";
import { useCatalog } from "./hooks/useCatalog";
import { useRecommendations } from "./hooks/useRecommendations";

export default function App() {
  const catalog = useCatalog();
  const recommendations = useRecommendations();

  return (
    <div className="page-shell">
      <HeroSection stats={catalog.stats} />

      <RecommendationsPanel {...recommendations} />

      <main className="layout">
        <CatalogBrowser {...catalog} />

        <aside className="panel details-panel">
          <ProductDetails
            product={catalog.selectedProduct}
            loading={catalog.detailsLoading}
          />
        </aside>
      </main>
    </div>
  );
}
