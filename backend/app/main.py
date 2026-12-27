"""Application factory. Every router is mounted under /api, as in docs/api/openapi.yaml."""

from fastapi import FastAPI

from app import auth, courses, health
from app.shared.config import get_settings
from app.shared.errors import install_error_handlers
from app.shared.request_log import install_request_log

API_PREFIX = "/api"


def create_app() -> FastAPI:
    # The contract is docs/api/openapi.yaml (design-first), so FastAPI's generated docs are off.
    app = FastAPI(title="ModHub API", docs_url=None, redoc_url=None, openapi_url=None)
    install_error_handlers(app)
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(auth.router, prefix=API_PREFIX)
    # Include /courses/search (SCRUM-21/T4) above this line: otherwise "search" is read as a
    # course_id and answers 400 (SCRUM-19 design §3). /courses/departments is declared in the
    # courses router itself, before /courses/{course_id}.
    app.include_router(courses.router, prefix=API_PREFIX)
    # Added last, so it stays the outermost middleware and times and logs everything inside.
    install_request_log(app, get_settings().log_level)
    return app


app = create_app()
