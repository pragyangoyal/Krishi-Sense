import os
from collections import OrderedDict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from time import monotonic

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend import auth, evaluation, farms, records, satellite, twin, weather
from backend.database import DB, database_url, make_engine

DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


class ErrorDetail(BaseModel):
    detail: str


class AuthLimiter:
    """Local prototype only. A shared rate limiter is needed for multiple workers."""

    def __init__(self):
        self.attempts: OrderedDict[str, deque[float]] = OrderedDict()

    def allow(self, client: str) -> bool:
        now = monotonic()
        attempts = self.attempts.setdefault(client, deque())
        self.attempts.move_to_end(client)
        if len(self.attempts) > 4096:
            self.attempts.popitem(last=False)
        while attempts and attempts[0] <= now - 60:
            attempts.popleft()
        if len(attempts) >= 20:
            return False
        attempts.append(now)
        return True


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(
        title="KrishiSense",
        version="0.1.0",
        lifespan=lifespan,
        responses={422: {"description": "Invalid input", "model": ErrorDetail}},
    )
    app.state.engine = make_engine(database_url())
    app.state.auth_limiter = AuthLimiter()
    allowed_hosts = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver")
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=[h.strip() for h in allowed_hosts.split(",")],
    )

    @app.middleware("http")
    async def browser_policy(request: Request, call_next):
        path = request.url.path
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            if origin and origin != str(request.base_url).rstrip("/"):
                return JSONResponse(
                    {"detail": "Cross-origin request blocked."}, status_code=403
                )
        response = await call_next(request)
        if path.startswith(("/api/auth", "/api/farms")):
            response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, error: RequestValidationError):
        # Pydantic errors can include complete request bodies, including credentials.
        first = error.errors()[0]
        field = ".".join(map(str, first["loc"][1:]))
        message = first["msg"].removeprefix("Value error, ")
        detail = f"{field}: {message}" if field else message
        return JSONResponse({"detail": detail}, status_code=422)

    @app.get("/api/health")
    def health(db: DB):
        db.execute(text("SELECT 1 FROM users LIMIT 1"))
        return {"status": "ok"}

    app.include_router(auth.router)
    app.include_router(farms.router)
    app.include_router(records.router)
    app.include_router(satellite.router)
    app.include_router(twin.router)
    app.include_router(evaluation.router)
    app.include_router(weather.router)
    # A catch-all static mount would swallow API redirects and 404s.
    if (DIST / "index.html").is_file() and (DIST / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

        @app.get("/", include_in_schema=False)
        def dashboard() -> FileResponse:
            return FileResponse(
                DIST / "index.html", headers={"Cache-Control": "no-cache"}
            )

    return app


app = create_app()
