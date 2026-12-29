from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

import app.models  # noqa: F401
from app.api import (
    analytics,
    audit,
    auth,
    incidents,
    oncall,
    organizations,
    postmortems,
    services,
    users,
    webhooks,
)
from app.api import status as status_api
from app.core.config import get_settings
from app.core.database import Base, engine
from app.core.exceptions import register_exception_handlers
from app.core.logging import RequestContextMiddleware, configure_logging
from app.core.rate_limit import RateLimitMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach baseline defensive HTTP security headers to all responses."""

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        return response


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(
        level="DEBUG" if settings.DEBUG else "INFO",
        json_logs=settings.is_production,
    )
    Base.metadata.create_all(bind=engine)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=f"{settings.APP_NAME} API",
        version=settings.APP_VERSION,
        description="Engineering incident management, on-call scheduling, SLA tracking, and postmortem platform.",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RateLimitMiddleware, max_requests=settings.RATE_LIMIT_REQUESTS_PER_MINUTE)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {
            "status": "ok",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.APP_ENV,
        }

    api_v1 = APIRouter(prefix=settings.API_V1_PREFIX)
    api_v1.include_router(auth.router)
    api_v1.include_router(users.router)
    api_v1.include_router(organizations.router)
    api_v1.include_router(services.router)
    api_v1.include_router(incidents.router)
    api_v1.include_router(oncall.router)
    api_v1.include_router(postmortems.router)
    api_v1.include_router(analytics.router)
    api_v1.include_router(audit.router)
    api_v1.include_router(webhooks.router)
    api_v1.include_router(status_api.router)
    app.include_router(api_v1)

    return app


app = create_app()
