"""Application factory. Every router is mounted under /api, as in docs/api/openapi.yaml."""

from fastapi import FastAPI

from app import auth, courses, health, instructor, search
from app.shared.config import get_settings
from app.shared.errors import install_error_handlers
from app.shared.request_log import install_request_log

API_PREFIX = "/api"


def create_app() -> FastAPI:
    settings = get_settings()
    # Checked here and not in Settings, which app.migrate and app.seed read too.
    if settings.app_env == "production" and settings.auth_provider == "mock":
        raise RuntimeError(
            "Refused to start: APP_ENV is production and AUTH_PROVIDER is mock, so anyone could "
            "sign in as a test account. Set AUTH_PROVIDER=sso and SSO_LOGIN_URL."
        )

    # The contract is docs/api/openapi.yaml (design-first), so FastAPI's generated docs are off.
    app = FastAPI(title="ModHub API", docs_url=None, redoc_url=None, openapi_url=None)
    install_error_handlers(app)
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(auth.router, prefix=API_PREFIX)
    # Left out under SSO, so every request there is a 404. A dependency could not do that:
    # FastAPI reads the body first and answers 400 to broken JSON.
    if settings.auth_provider == "mock":
        app.include_router(auth.mock_router, prefix=API_PREFIX)
    # Before the courses router: otherwise "search" is read as a course_id and answers 400
    # (SCRUM-19 design §3). /courses/departments is declared in the courses router itself,
    # before /courses/{course_id}.
    app.include_router(search.router, prefix=API_PREFIX)
    app.include_router(courses.router, prefix=API_PREFIX)
    app.include_router(instructor.router, prefix=API_PREFIX)
    # Added last, so it stays the outermost middleware and times and logs everything inside.
    install_request_log(app, settings.log_level)
    return app


app = create_app()
