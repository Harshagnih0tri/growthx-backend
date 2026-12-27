from types import SimpleNamespace

from app.services import retrieval_service


def test_returns_the_three_closest_chunks_in_order(monkeypatch):
    """Fake embeddings keep this test free, fast and offline."""
    chunks = [
        SimpleNamespace(content="opposite", embedding=[-1.0, 0.0]),
        SimpleNamespace(content="third", embedding=[1.0, 1.0]),
        SimpleNamespace(content="first", embedding=[5.0, 0.0]),  # length should not matter, only direction
        SimpleNamespace(content="second", embedding=[1.0, 0.2]),
    ]
    monkeypatch.setattr(retrieval_service, "get_chunks_by_user", lambda db, user_id: chunks)
    monkeypatch.setattr(retrieval_service, "embed_text", lambda text: [1.0, 0.0])

    result = retrieval_service.retrieve_relevant_chunks(None, SimpleNamespace(id=1), "question")

    assert [chunk.content for chunk in result] == ["first", "second", "third"]


def test_no_documents_means_no_embedding_call(monkeypatch):
    def fail(text):
        raise AssertionError("should not call the embeddings API")

    monkeypatch.setattr(retrieval_service, "get_chunks_by_user", lambda db, user_id: [])
    monkeypatch.setattr(retrieval_service, "embed_text", fail)
    assert retrieval_service.retrieve_relevant_chunks(None, SimpleNamespace(id=1), "question") == []
