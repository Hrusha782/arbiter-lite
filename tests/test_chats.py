from fastapi.testclient import TestClient


def test_history_and_clear(client: TestClient) -> None:
    created = client.post("/chats", json={"title": "Demo"})
    assert created.status_code == 201
    chat = created.json()
    path = f"/chats/{chat['id']}"
    assert client.get(path).json() == chat
    for content in ("first", "explain Python"):
        sent = client.post(f"{path}/messages", json={"content": content})
        assert sent.status_code == 200
        assert sent.json()["user"]["content"] == content
    active = client.get(f"{path}/messages").json()
    assert [message["role"] for message in active] == ["user", "assistant"] * 2
    assert client.post(f"{path}/messages", json={"content": "/clear"}).json() == {"superseded": 4}
    assert client.post(f"{path}/clear").json() == {"superseded": 0}
    assert client.get(f"{path}/messages").json() == []
    history = client.get(f"{path}/messages", params={"include_superseded": True}).json()
    assert len(history) == 4 and all(message["superseded"] for message in history)
    assert client.get(f"/messages/{history[0]['id']}").json() == history[0]


def test_unknown_chat(client: TestClient) -> None:
    assert client.get("/chats/1").status_code == 404
    assert client.get("/chats/1/messages").status_code == 404
    assert client.post("/chats/1/messages", json={"content": "Hi"}).status_code == 404
    assert client.post("/chats/1/clear").status_code == 404
