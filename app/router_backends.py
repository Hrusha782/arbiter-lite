import math
from typing import Protocol

import httpx
from pydantic import ValidationError

from app.config import Settings
from app.metrics import Metrics
from app.schemas import MODES, Domain, Mode, RouteResult

MODE_WORDS: dict[Mode, tuple[str, ...]] = {
    "planned": ("plan", "deploy", "implement", "план", "развер", "реализ"),
    "research": ("research", "find sources", "исслед", "источник"),
    "study": ("study", "explain", "учеб", "объясни"),
    "idea": ("idea", "brainstorm", "идея", "идеи", "придумай"),
}
DOMAIN_WORDS: dict[Domain, tuple[str, ...]] = {
    "dev": ("code", "python", "код", "программ"),
    "ops": ("docker", "deploy", "server", "сервер", "развер"),
    "research": ("research", "sources", "исслед", "источник"),
    "media": ("video", "audio", "image", "видео", "звук", "изображ"),
}


class Router(Protocol):
    def route(self, text: str) -> RouteResult: ...


class RulesRouter:
    def route(self, text: str) -> RouteResult:
        folded = text.casefold()
        mode = next(
            (mode for mode, words in MODE_WORDS.items() if any(word in folded for word in words)),
            "quick",
        )
        domains = [
            domain
            for domain, words in DOMAIN_WORDS.items()
            if any(word in folded for word in words)
        ]
        return RouteResult(
            ok=True,
            choice=mode,
            probabilities=dict.fromkeys(MODES, 0.0) | {mode: 1.0},
            domains=domains,
            backend="rules",
        )


class LayaRouter:
    def __init__(self, client: httpx.Client, metrics: Metrics) -> None:
        self.client = client
        self.metrics = metrics
        self.rules = RulesRouter()

    def health(self) -> bool:
        try:
            self.client.get("/health").raise_for_status()
        except httpx.HTTPError:
            return False
        return True

    def fallback(self, text: str, reason: str) -> RouteResult:
        self.metrics.fallbacks.labels(reason).inc()
        return self.rules.route(text).model_copy(update={"backend": "rules-fallback"})

    def route(self, text: str) -> RouteResult:
        try:
            response = self.client.post("/route", json={"request": text})
            response.raise_for_status()
        except httpx.HTTPStatusError:
            return self.fallback(text, "http")
        except httpx.RequestError:
            return self.fallback(text, "network")

        try:
            payload = response.json()
            if not isinstance(payload, dict) or type(payload.get("ok")) is not bool:
                raise ValueError("Invalid Laya envelope")
            if not payload["ok"] or payload.get("choice") in (None, "abstain"):
                return self.fallback(text, "abstain")
            result = RouteResult.model_validate(payload | {"backend": "laya"})
            probabilities = list(result.probabilities.values())
            if not all(0 <= p <= 1 for p in probabilities) or not math.isclose(
                sum(probabilities), 1.0, abs_tol=0.01
            ):
                raise ValueError("Invalid probabilities")
        except (ValueError, ValidationError):
            return self.fallback(text, "malformed")
        return result


def get_router(settings: Settings, metrics: Metrics, client: httpx.Client) -> Router:
    return LayaRouter(client, metrics) if settings.router_backend == "laya" else RulesRouter()
