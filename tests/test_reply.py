from fastapi.testclient import TestClient


def test_reply_to_superseded_and_reject_other_chat(client: TestClient) -> None:
    chat = client.post("/chats", json={}).json()["id"]
    other = client.post("/chats", json={}).json()["id"]
    messages = f"/chats/{chat}/messages"
    original = client.post(messages, json={"content": "remember this"}).json()["user"]
    message_id = original["id"]
    assert client.post(f"/chats/{chat}/clear").json() == {"superseded": 2}
    body = {"content": f"/reply {message_id} continue"}
    response = client.post(messages, json=body)
    assert response.status_code == 200
    pair = response.json()
    assert pair["user"]["content"] == "continue"
    assert pair["user"]["reply_to_id"] == pair["assistant"]["reply_to_id"] == message_id
    assert f"reply_to=#{message_id}" in pair["assistant"]["content"]
    assert "remember this" in pair["assistant"]["content"]
    assert "0 active messages" in pair["assistant"]["content"]
    assert client.post(f"/chats/{other}/messages", json=body).status_code == 400
    assert client.post(messages, json={"content": "/reply 999 continue"}).status_code == 404
    assert client.post(messages, json={"content": "/reply 1"}).status_code == 400
