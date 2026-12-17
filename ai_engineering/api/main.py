"""FastAPI entry point and dependency composition."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .repositories import CsvRepository, DatasetRepository
from .routers import health_router, router
from .services import DatasetError, DatasetService


def create_app(storage_dir: Path | None = None) -> FastAPI:
    root = Path(storage_dir or os.environ.get("DATASET_API_STORAGE", ".dataset-api"))
    csv_store = CsvRepository(root / "csv")
    metadata = DatasetRepository(root / "metadata.sqlite3")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        csv_store.root.mkdir(parents=True, exist_ok=True)
        metadata.initialize()
        app.state.dataset_service = DatasetService(metadata, csv_store)
        yield

    app = FastAPI(title="Dataset Management API", version="1.0.0", lifespan=lifespan)

    @app.exception_handler(DatasetError)
    async def dataset_error(request: Request, error: DatasetError):
        return JSONResponse(status_code=error.status, content={"detail": error.detail})

    app.include_router(health_router)
    app.include_router(router)
    return app


app = create_app()
