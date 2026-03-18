from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ...config import FRONTEND_DIR


router = APIRouter(include_in_schema=False)


@router.get("/")
def index():
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend not found")
    return FileResponse(index_file)


@router.get("/{full_path:path}")
def frontend_routes(full_path: str):
    requested = FRONTEND_DIR / full_path
    frontend_root = Path(FRONTEND_DIR).resolve()
    requested_path = requested.resolve()

    if requested.is_file() and str(requested_path).startswith(str(frontend_root)):
        return FileResponse(requested)

    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    raise HTTPException(status_code=404, detail="Resource not found")
