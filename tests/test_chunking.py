from app.services.document_service import CHUNK_SIZE, _chunk_text


def test_sentences_are_never_cut():
    text = " ".join(f"This is sentence number {i}." for i in range(100))
    chunks = _chunk_text(text)
    assert len(chunks) > 1
    assert all(chunk.endswith(".") and len(chunk) <= CHUNK_SIZE for chunk in chunks)
    assert " ".join(chunks) == text


def test_paragraphs_stay_apart_and_headings_stay_with_their_text():
    text = "FOOD\n\nEat 130 grams of protein.\n\nSLEEP\n\nLights off by eleven."
    assert _chunk_text(text) == ["FOOD Eat 130 grams of protein.", "SLEEP Lights off by eleven."]


def test_text_without_full_stops_is_still_split():
    chunks = _chunk_text("a" * (CHUNK_SIZE * 2 + 10))
    assert [len(chunk) for chunk in chunks] == [CHUNK_SIZE, CHUNK_SIZE, 10]


def test_blank_text_has_no_chunks():
    assert _chunk_text(" \n\n \n") == []
