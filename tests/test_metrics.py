from fastapi.testclient import TestClient


def test_template_labels(client: TestClient) -> None:
    client.get("/health")
    client.get("/chats/8675309")
    client.get("/not-a-route/8675309")
    client.post("/route", json={"request": "hi"})
    scrape = client.get("/metrics")
    assert scrape.status_code == 200
    assert "http_requests_total" in scrape.text
    assert 'path="/chats/{chat_id}"' in scrape.text
    assert 'path="unmatched"' in scrape.text
    assert "8675309" not in scrape.text
    assert "arbiter_routes_total" in scrape.text
    assert "http_request_duration_seconds_bucket" in scrape.text
    assert "arbiter_app_info" in scrape.text
