"""Builds the FastAPI application."""

from __future__ import annotations

import mimetypes
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app import config, database
from app.api import alisha, irai, jehal
from app.errors import install_error_handlers
from app.models import ErrorResponse
from app.security import SessionGuard, token_in_contract

DOCS_FILES = Path(__file__).parent / "swagger_ui"
UI_FILES = config.PROJECT_ROOT / "ui"

# Some Windows PCs have a registry entry that serves .js files as plain text.
mimetypes.add_type("text/javascript", ".js")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    folder = config.data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    database.migrate(folder / database.FILE_NAME)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Offline Document Intelligence API",
        version="1.0.0-draft",
        lifespan=lifespan,
        docs_url=None,  # The built-in docs page loads files from the internet.
        redoc_url=None,
        # FastAPI can be told by environment variables to send telemetry. Never here.
        telemetry={"auto_configure": False},
        generate_unique_id_function=lambda route: route.name,
    )
    app.state.session_token = None  # See app/security.py.
    app.add_middleware(SessionGuard)
    install_error_handlers(app)

    errors = {code: {"model": ErrorResponse} for code in (401, 404, 422)}
    for router in (jehal.router, irai.router, alisha.router):
        app.include_router(
            router, prefix="/v1", dependencies=[Depends(token_in_contract)], responses=errors
        )

    app.mount("/docs-files", StaticFiles(directory=DOCS_FILES), name="docs-files")

    @app.get("/docs", include_in_schema=False)
    def docs() -> HTMLResponse:
        return get_swagger_ui_html(
            openapi_url="/openapi.json",
            title=app.title,
            swagger_js_url="/docs-files/swagger-ui-bundle.js",
            swagger_css_url="/docs-files/swagger-ui.css",
            swagger_favicon_url="/docs-files/favicon-32x32.png",
            swagger_ui_parameters={"validatorUrl": None},
        )

    # Screens served from here share the API's address, so they need no CORS rules.
    if UI_FILES.is_dir():
        app.mount("/ui", StaticFiles(directory=UI_FILES, html=True), name="ui")

    return app


app = create_app()
