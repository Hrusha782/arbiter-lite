import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session


def test_healthy(client: TestClient) -> None:
    assert client.get("/").json()["service"] == "arbiter-lite"
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok", "version": "0.1.0"}


def test_database_outage(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def unavailable(*args: object, **kwargs: object) -> None:
        raise OperationalError("SELECT 1", {}, RuntimeError("DB unavailable"))

    monkeypatch.setattr(Session, "execute", unavailable)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "error"}
def test_demo_fail() -> None:
    assert 1 == 2
