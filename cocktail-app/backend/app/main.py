import json
import logging
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from .core.config import FRONTEND_ORIGINS, UPLOAD_DIR
from .database.migrations import upgrade_database
from .database.session import engine
from .exceptions import (
    global_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from . import models  # noqa: F401  # Register the SQLAlchemy models in Base.metadata.
from .routes import auth, business, cocktails, external_catalog, orders, service_addons, uploads


http_logger = logging.getLogger("app.http")
http_logger.setLevel(logging.INFO)
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def create_app() -> FastAPI:
    upgrade_database(engine)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    application = FastAPI(
        title="Estanco y Coctelería El Grillo",
        version="1.0.0",
        description="API versionada para catálogo, clientes, pedidos y administración.",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=FRONTEND_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Accept", "Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )

    @application.middleware("http")
    async def log_request(request, call_next):
        supplied_id = request.headers.get("X-Request-ID", "")
        request_id = supplied_id if REQUEST_ID_PATTERN.fullmatch(supplied_id) else uuid.uuid4().hex
        request.state.request_id = request_id
        started_at = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        http_logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                    "request_id": request_id,
                    "actor_id": getattr(request.state, "actor_id", None),
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round((time.perf_counter() - started_at) * 1000, 2),
                },
                separators=(",", ":"),
            )
        )
        return response

    application.add_exception_handler(Exception, global_exception_handler)
    application.add_exception_handler(StarletteHTTPException, http_exception_handler)
    application.add_exception_handler(RequestValidationError, validation_exception_handler)

    application.include_router(auth.router, prefix="/api/v1")
    application.include_router(cocktails.router, prefix="/api/v1")
    application.include_router(uploads.router, prefix="/api/v1")
    application.include_router(service_addons.router, prefix="/api/v1")
    application.include_router(orders.router, prefix="/api/v1")
    application.include_router(external_catalog.router, prefix="/api/v1")
    application.include_router(business.router, prefix="/api/v1")

    @application.get("/health", tags=["operations"])
    def health():
        return {"status": "ok"}

    @application.get("/ready", tags=["operations"])
    def ready():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}

    application.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
    catalog_images = Path(__file__).with_name("static") / "catalog"
    application.mount("/catalog-images", StaticFiles(directory=catalog_images), name="catalog-images")
    return application


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
