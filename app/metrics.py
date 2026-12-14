from time import perf_counter

from fastapi import Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    Info,
    generate_latest,
)
from starlette.middleware.base import RequestResponseEndpoint

from app.config import Settings

METHODS = frozenset(
    {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE", "CONNECT"}
)


class Metrics:
    def __init__(self, settings: Settings) -> None:
        self.registry = CollectorRegistry()
        self.requests = Counter(
            "http_requests_total",
            "HTTP requests",
            ("method", "path", "status"),
            registry=self.registry,
        )
        self.duration = Histogram(
            "http_request_duration_seconds",
            "Request processing time",
            ("method", "path"),
            registry=self.registry,
        )
        self.routes = Counter(
            "arbiter_routes_total", "Routing decisions", ("mode", "backend"), registry=self.registry
        )
        self.fallbacks = Counter(
            "arbiter_router_fallbacks_total", "Laya fallbacks", ("reason",), registry=self.registry
        )
        for reason in ("network", "http", "malformed", "abstain"):
            self.fallbacks.labels(reason)
        Info("arbiter_app", "Service configuration", registry=self.registry).info(
            {"version": settings.app_version, "router_backend": settings.router_backend}
        )

    async def middleware(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        start = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            path = getattr(request.scope.get("route"), "path", "unmatched")
            method = request.method if request.method in METHODS else "OTHER"
            self.requests.labels(method, path, status).inc()
            self.duration.labels(method, path).observe(perf_counter() - start)

    def response(self) -> Response:
        return Response(generate_latest(self.registry), media_type=CONTENT_TYPE_LATEST)
