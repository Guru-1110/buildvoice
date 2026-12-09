from collections import deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from hashlib import sha256
from ipaddress import ip_address
from time import monotonic

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .config import Settings, settings
from .db import connect, initialize
from .errors import DeskError
from .routes import bench, health, order, stock, voice


def problem(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        {"error": {"code": code, "message": message}}, status_code=status
    )


class RequestLimits:
    def __init__(self, app: ASGIApp, render: bool):
        self.app = app
        self.render = render
        self.hits: dict[tuple[bytes, bool], deque[float]] = {}
        self.cleaned = monotonic()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        now = monotonic()
        if now - self.cleaned >= 60:
            self.hits = {k: q for k, q in self.hits.items() if q and q[-1] > now - 60}
            self.cleaned = now
        host = (scope.get("client") or ("unknown",))[0]
        if self.render:
            try:
                if ip_address(host).is_private:
                    forwarded = (
                        dict(scope["headers"])
                        .get(b"cf-connecting-ip", b"")
                        .decode("ascii")
                    )
                    host = str(ip_address(forwarded))
            except ValueError:
                pass  # Keep the socket address when the edge header is unavailable.
        speech = scope["path"].startswith("/api/voice/")
        bucket = self.hits.setdefault((sha256(host.encode()).digest(), speech), deque())
        while bucket and bucket[0] <= now - 60:
            bucket.popleft()
        if len(bucket) >= (6 if speech else 60):
            await problem(
                429, "rate_limit", "Too many requests. Try again in a minute."
            )(scope, receive, send)
            return
        bucket.append(now)
        limit = 5_000_000 if scope["path"] == "/api/voice/transcribe" else 64_000
        data = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(data) + len(chunk) > limit:
                await problem(413, "too_large", "The request exceeds the size limit.")(
                    scope, receive, send
                )
                return
            data.extend(chunk)
            if not message.get("more_body", False):
                break
        consumed = False

        async def bounded() -> Message:
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": bytes(data), "more_body": False}

        await self.app(scope, bounded, send)


def create_app(cfg: Settings = settings) -> FastAPI:
    engine = connect(cfg.database_url.get_secret_value())

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        initialize(engine)
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="BuildVoice", lifespan=lifespan)
    app.state.engine = engine
    app.state.settings = cfg
    app.add_middleware(RequestLimits, render=cfg.render)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[cfg.frontend_origin.rstrip("/")],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["X-Speech-Mode"],
    )

    @app.exception_handler(DeskError)
    async def desk_error(_request: Request, error: DeskError) -> JSONResponse:
        return problem(error.status, error.code, error.message)

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        _request: Request, _error: RequestValidationError
    ) -> JSONResponse:
        return problem(422, "validation", "Check the submitted fields and try again.")

    @app.exception_handler(HTTPException)
    async def http_error(_request: Request, error: HTTPException) -> JSONResponse:
        return problem(
            error.status_code, "http_error", "The requested operation is unavailable."
        )

    @app.exception_handler(Exception)
    async def unexpected_error(_request: Request, _error: Exception) -> JSONResponse:
        return problem(
            500, "internal", "The desk could not finish this request. Please try again."
        )

    for group in (health, stock, order, voice, bench):
        app.include_router(group.router)
    return app


app = create_app()
