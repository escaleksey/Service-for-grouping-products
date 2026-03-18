from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from ..config import FRONTEND_DIR, settings
from .routes.api import router as api_router
from .routes.frontend import router as frontend_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="Product Grouping Service",
        description="API for browsing products, categories and related recommendations.",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    if FRONTEND_DIR.exists():
        app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    app.include_router(frontend_router)
    return app


app = create_app()
