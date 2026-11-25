import pytest

import app as chat_app


@pytest.fixture
def client(monkeypatch):
    chat_app.app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-not-for-production",
    )

    stored_messages = {}

    def fake_save(conversation_id, role, content, new=False):
        if new:
            stored_messages[conversation_id] = []

        stored_messages.setdefault(conversation_id, []).append(
            {"role": role, "content": content}
        )

    def fake_get(conversation_id):
        return list(stored_messages.get(conversation_id, []))

    def fake_ollama(messages):
        return "Hello from the test model!"

    monkeypatch.setattr(chat_app, "save_message", fake_save)
    monkeypatch.setattr(chat_app, "get_messages", fake_get)
    monkeypatch.setattr(chat_app, "ask_ollama", fake_ollama)

    return chat_app.app.test_client()


def test_chat_pages(client):
    for path in ("/week5/", "/viikko5/"):
        response = client.get(path)
        assert response.status_code == 200
        assert b"api/chat" in response.data


def test_empty_message_rejected(client):
    response = client.post(
        "/viikko5/api/chat",
        json={"message": ""},
    )
    assert response.status_code == 400


def test_chat_and_history(client):
    response = client.post(
        "/viikko5/api/chat",
        json={"message": "Hello"},
    )

    assert response.status_code == 200
    assert response.json["reply"] == "Hello from the test model!"

    history = client.get("/viikko5/api/history")
    assert history.status_code == 200
    assert history.json["messages"] == [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hello from the test model!"},
    ]


def test_new_conversation(client):
    client.post(
        "/viikko5/api/chat",
        json={"message": "First message"},
    )

    response = client.post("/viikko5/api/new")
    assert response.status_code == 200

    history = client.get("/viikko5/api/history")
    assert history.json["messages"] == []


def test_new_browser_session_is_empty(client):
    client.post(
        "/viikko5/api/chat",
        json={"message": "Private conversation"},
    )

    other_browser = chat_app.app.test_client()
    response = other_browser.get("/viikko5/api/history")

    assert response.json["messages"] == []


def test_health_endpoint(client):
    response = client.get("/viikko5/health")

    assert response.status_code == 200
    assert response.json["status"] == "ok"
    assert response.json["sha"]
