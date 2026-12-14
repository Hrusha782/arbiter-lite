import json

import httpx
import pytest
from fastapi.testclient import TestClient
from prometheus_client import CollectorRegistry

from app.config import Settings
from app.main import create_app
from app.metrics import Metrics
from app.router_backends import LayaRouter


def test_laya_success(settings: Settings) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST" and request.url.path == "/route"
        assert json.loads(request.content) == {"request": "hi"}
        return httpx.Response(
            200, json={"ok": True, "choice": "idea", "probabilities": {"idea": 1}, "domains": []}
        )

    cfg = settings.model_copy(update={"router_backend": "laya"})
    with TestClient(create_app(cfg, laya_transport=httpx.MockTransport(respond))) as client:
        response = client.post("/route", json={"request": "hi"})
        assert response.status_code == 200
        assert response.json()["choice"] == "idea"
        assert response.json()["backend"] == "laya"


@pytest.mark.parametrize("reason", ["network", "abstain", "malformed", "http"])
def test_laya_fallback(settings: Settings, reason: str) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        if reason == "network":
            raise httpx.ConnectError("offline", request=request)
        if reason == "http":
            return httpx.Response(502)
        if reason == "malformed":
            return httpx.Response(200, content=b"not-json")
        return httpx.Response(200, json={"ok": False})

    cfg = settings.model_copy(update={"router_backend": "laya"})
    with TestClient(create_app(cfg, laya_transport=httpx.MockTransport(respond))) as client:
        result = client.post("/route", json={"request": "Explain Python"}).json()
        assert result["choice"] == "study" and result["backend"] == "rules-fallback"
        assert (
            f'arbiter_router_fallbacks_total{{reason="{reason}"}} 1.0'
            in client.get("/metrics").text
        )


def test_laya_health(settings: Settings) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET" and request.url.path == "/health"
        return httpx.Response(200)

    with httpx.Client(base_url=settings.laya_url, transport=httpx.MockTransport(respond)) as http:
        metrics = Metrics(settings)
        assert isinstance(metrics.registry, CollectorRegistry)
        assert LayaRouter(http, metrics).health()
