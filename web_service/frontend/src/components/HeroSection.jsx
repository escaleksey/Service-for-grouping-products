import StatCard from "./StatCard";

export default function HeroSection({ stats }) {
  return (
    <header className="hero">
      <div>
        <p className="eyebrow">Product Grouping Service</p>
        <h1>Сервис для группировки товаров</h1>
        <p className="hero-text">
          На основе вашего json формирует список товаров, которые можно предлагать вместе
        </p>
      </div>

      <div className="stats-grid">
        <StatCard label="Товаров" value={stats?.products_total ?? "..."} />
        <StatCard label="Категорий" value={stats?.categories_total ?? "..."} />
        <StatCard label="Связей" value={stats?.relations_total ?? "..."} />
      </div>
    </header>
  );
}
