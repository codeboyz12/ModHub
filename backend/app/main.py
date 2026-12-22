"""Application factory. Every router is mounted under /api, as in docs/api/openapi.yaml."""

from fastapi import FastAPI

from app import health
from app.shared.errors import install_error_handlers

API_PREFIX = "/api"


def create_app() -> FastAPI:
    # The contract is docs/api/openapi.yaml (design-first), so FastAPI's generated docs are off.
    app = FastAPI(title="ModHub API", docs_url=None, redoc_url=None, openapi_url=None)
    install_error_handlers(app)
    app.include_router(health.router, prefix=API_PREFIX)
    return app


app = create_app()
