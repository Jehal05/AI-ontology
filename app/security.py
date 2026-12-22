"""The one place that decides whether a /v1 request may proceed.

TODAY:    app.state.session_token is None, so requests without a token pass.
TOMORROW: the app window creates a random token at start-up and sets
          app.state.session_token. Every /v1 request is then checked here, before
          its body is read. Nothing else needs to change. Still to add then:
          write each refusal to activity_log.

Never log the token and never accept it in a URL.
"""

from __future__ import annotations

import secrets

from fastapi.security import APIKeyHeader
from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from app.errors import error_response

TOKEN_HEADER = "X-Session-Token"
LOCAL_HOSTS = {"127.0.0.1", "localhost"}

# Puts the header into openapi.json and the docs page. It does not enforce anything.
token_in_contract = APIKeyHeader(
    name=TOKEN_HEADER,
    auto_error=False,
    description="Random token, new at each app start. Enforced from 23 December.",
)


class SessionGuard:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            request = Request(scope)

            # Stops a web page that points its own domain name at 127.0.0.1.
            if request.url.hostname not in LOCAL_HOSTS:
                refused = error_response(403, "HOST_NOT_ALLOWED", "Only this PC may connect.")
                return await refused(scope, receive, send)

            expected = request.app.state.session_token
            if expected is not None and request.url.path.startswith("/v1"):
                given = request.headers.get(TOKEN_HEADER, "")
                if not secrets.compare_digest(given.encode(), expected.encode()):
                    refused = error_response(
                        401, "SESSION_TOKEN_REQUIRED", "This request did not come from the app."
                    )
                    return await refused(scope, receive, send)

        await self.app(scope, receive, send)
