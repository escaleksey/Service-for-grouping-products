# Web Service

В папке `web_service` находится веб-приложение из двух частей:

- `backend` - FastAPI backend для API товаров, категорий и связанных покупок.
- `frontend` - React-приложение на Vite.

## Запуск через Docker Compose

```bash
docker-compose up --build
```

После запуска:

- frontend: `http://localhost:5173`
- backend API: `http://localhost:8000/api`

## Запуск локально

1. Поднять PostgreSQL:

```bash
docker compose up -d postgres
```

2. Установить зависимости backend:

```bash
pip install -r web_service/backend/requirements.txt
```

3. Запустить backend:

```bash
python -m web_service.backend.main
```

4. Установить зависимости frontend:

```bash
cd web_service/frontend
npm install
```

5. Запустить frontend:

```bash
npm run dev
```

Backend будет доступен на `http://localhost:8000`, frontend на `http://localhost:5173`.
