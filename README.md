# Service for Grouping Products

Сервис для просмотра каталога товаров, анализа связанных покупок и построения рекомендаций на основе данных Amazon.

Проект состоит из backend на FastAPI, frontend на React/Vite, PostgreSQL с подготовленным импортом данных и Docker-инфраструктуры для локального запуска и публикации контейнеров.

## Возможности

- просмотр каталога товаров с пагинацией, поиском и фильтрацией по категориям
- просмотр карточки товара, его категорий и связанных товаров
- анализ пользовательского набора товаров и поиск связей между ними
- экспорт результатов рекомендаций в JSON
- запуск через Docker Compose
- CI/CD через GitHub Actions

## Стек

- `FastAPI`
- `React`
- `Vite`
- `PostgreSQL`
- `Nginx`
- `Docker` / `Docker Compose`
- `GitHub Actions`

## Структура репозитория

```text
.
├── docker-compose.yaml
├── parsers/
│   ├── init.sql
│   ├── csv_to_db.py
│   └── products.csv
├── web_service/
│   ├── backend/
│   │   ├── dto/
│   │   ├── httpapi/
│   │   ├── repo/
│   │   ├── service/
│   │   └── tests/
│   └── frontend/
│       ├── src/
│       └── nginx.conf
└── .github/workflows/
    ├── ci.yml
    └── cd.yml
```

## Архитектура

### Backend

Backend построен по послойной архитектуре:

- `httpapi` — FastAPI routes и HTTP-контракты
- `service` — бизнес-логика
- `repo` — доступ к данным PostgreSQL
- `dto` — Pydantic-схемы запросов и ответов

### Frontend

Frontend разбит на:

- `components` — UI-компоненты
- `hooks` — клиентская логика и работа с API
- `api.js` — HTTP helpers

## Быстрый старт через Docker Compose

### 1. Подготовить переменные окружения

Создайте `.env` на основе `.env.example`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=products
DB_USER=postgres
DB_PASSWORD=postgres
```

### 2. Запустить сервисы

```bash
docker compose up --build
```

После запуска будут доступны:

- frontend: `http://localhost:5173`
- backend API: `http://localhost:8000/api`
- healthcheck: `http://localhost:8000/api/health`

## Локальная разработка без Docker

### Backend

1. Поднять PostgreSQL:

```bash
docker compose up -d postgres
```

2. Установить зависимости:

```bash
pip install -r web_service/backend/requirements.txt
```

3. Запустить backend:

```bash
python -m web_service.backend.main
```

Backend будет доступен по адресу `http://localhost:8000`.

### Frontend

1. Установить зависимости:

```bash
cd web_service/frontend
npm ci
```

2. Запустить dev server:

```bash
npm run dev
```

Frontend будет доступен по адресу `http://localhost:5173`.

## Основные API endpoints

### Сервисная информация

- `GET /api`
- `GET /api/health`
- `GET /api/stats`

### Каталог

- `GET /api/categories`
- `GET /api/products`
- `GET /api/products/{product_id}`
- `GET /api/products/{product_id}/related`

### Рекомендации

- `POST /api/recommendations`
- `POST /api/recommendations/export`

## Пример запроса на рекомендации

```json
{
  "items": [
    {
      "title": "Notebook Pro 15",
      "category": "Computers & Accessories"
    },
    {
      "title": "Wireless Mouse X200",
      "category": "Computer Accessories"
    }
  ],
  "limit_per_product": 10
}
```

## Экспорт рекомендаций

Результаты можно получить двумя способами:

- через frontend кнопкой `Экспорт JSON`
- через backend endpoint `POST /api/recommendations/export`

Endpoint возвращает JSON-файл `recommendations.json`.

## Docker-образы

В репозитории есть отдельные Dockerfile:

- [backend Dockerfile](./web_service/backend/Dockerfile)
- [frontend Dockerfile](./web_service/frontend/Dockerfile)

`docker-compose.yaml` поднимает:

- `postgres`
- `backend`
- `frontend`

## CI/CD

В проекте настроены GitHub Actions:

- `CI`:
  - запускает backend tests
  - собирает frontend
  - проверяет сборку Docker-образов
- `CD`:
  - публикует Docker-образы frontend и backend в `ghcr.io`

Workflow-файлы находятся в:

- [.github/workflows/ci.yml](./.github/workflows/ci.yml)
- [.github/workflows/cd.yml](./.github/workflows/cd.yml)

## Тесты

Запуск backend-тестов:

```bash
pytest web_service/backend/tests -q
```

## Полезные файлы

- [docker-compose.yaml](./docker-compose.yaml)
- [web_service/backend/httpapi/routes/api.py](./web_service/backend/httpapi/routes/api.py)
- [web_service/backend/service/recommendation_service.py](./web_service/backend/service/recommendation_service.py)
- [web_service/frontend/src/App.jsx](./web_service/frontend/src/App.jsx)

## Примечания

- `parsers/` содержит скрипты и SQL для подготовки и загрузки данных
- `ml_service/` сейчас практически не используется и может быть зарезервирован под дальнейшее развитие
