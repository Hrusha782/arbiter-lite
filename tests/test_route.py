import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize(
    ("request_text", "mode", "domains"),
    [
        ("hello", "quick", []),
        ("Explain Python", "study", ["dev"]),
        ("Придумай идеи для видео", "idea", ["media"]),
        ("Найди источники", "research", ["research"]),
        ("Deploy Docker on the server", "planned", ["ops"]),
    ],
)
def test_rules(client: TestClient, request_text: str, mode: str, domains: list[str]) -> None:
    response = client.post("/route", json={"request": request_text})
    assert response.status_code == 200
    result = response.json()
    assert result["ok"] and result["backend"] == "rules"
    assert result["choice"] == mode and result["domains"] == domains
    assert sum(result["probabilities"].values()) == 1
    assert result["probabilities"][mode] == 1
