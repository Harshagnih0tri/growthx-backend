from datetime import datetime, timedelta, timezone

import pytest

from app.database import SessionLocal
from app.models.document import DocumentChunk
from app.models.user import User
from app.services import demo_service, retrieval_service


@pytest.fixture(autouse=True)
def fake_embeddings(monkeypatch):
    monkeypatch.setattr(demo_service, "_plan", None)
    monkeypatch.setattr(demo_service, "embed_texts", lambda texts: [[float(i), 1.0] for i in range(len(texts))])
    monkeypatch.setattr(retrieval_service, "embed_text", lambda text: [0.0, 1.0])


def open_demo(client):
    response = client.post("/auth/demo")
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_demo_has_sample_data_everywhere(client):
    demo = open_demo(client)
    assert client.get("/users/me", headers=demo).json()["name"] == "Demo User"
    assert len(client.get("/habits/", headers=demo).json()) == 4
    assert len(client.get("/daily-progress/", headers=demo).json()) == 7
    assert client.get("/documents/", headers=demo).json()[0]["chunk_count"] > 5
    assert len(client.get("/documents/search", params={"q": "legs"}, headers=demo).json()) == 3


def test_visitors_do_not_share_an_account(client):
    first, second = open_demo(client), open_demo(client)
    client.post("/habits/", json={"name": "Only mine"}, headers=first)
    assert "Only mine" not in client.get("/habits/", headers=second).text


def test_demo_works_when_the_embeddings_api_is_down(client, monkeypatch):
    def down(texts):
        raise RuntimeError("API is down")

    monkeypatch.setattr(demo_service, "embed_texts", down)
    assert client.get("/documents/", headers=open_demo(client)).json() == []


def test_old_demo_accounts_are_deleted_but_real_users_stay(client, login):
    login("real@example.com")
    open_demo(client)
    with SessionLocal() as db:
        db.query(User).update({User.created_at: datetime.now(timezone.utc) - timedelta(days=2)})
        db.commit()
        chunks_before = db.query(DocumentChunk).count()

    open_demo(client)

    with SessionLocal() as db:
        assert db.query(User).count() == 2  # the real user and the new demo
        assert db.query(DocumentChunk).count() == chunks_before


def test_demo_accounts_are_capped(client, monkeypatch):
    monkeypatch.setattr(demo_service, "MAX_DEMO_ACCOUNTS", 1)
    open_demo(client)
    assert client.post("/auth/demo").status_code == 429
