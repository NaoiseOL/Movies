import httpx
import pytest
from fastapi.testclient import TestClient

from app import main, rag
from app.database import get_db
from app.main import app
from app.schemas import Intent, ParsedQuery


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()
    main.sessions.clear()


def test_chat_returns_answer_and_movies(client, monkeypatch):
    def fake_answer(db, question, history):
        movies = rag.get_relevant_movies(db, ParsedQuery(intent=Intent.MOVIE_INFO, title="Inception"))
        return ParsedQuery(intent=Intent.MOVIE_INFO, title="Inception"), movies, "An answer."

    monkeypatch.setattr(rag, "answer_question", fake_answer)

    response = client.post("/chat", json={"message": "Tell me about Inception"})

    assert response.status_code == 200
    body = response.json()
    assert body["intent"] == "movie_info"
    assert body["answer"] == "An answer."
    assert body["movies"][0]["title"] == "Inception"
    assert body["session_id"]


def test_chat_returns_503_when_llm_is_down(client, monkeypatch):
    def down(*args):
        raise httpx.ConnectError("Ollama not running")

    monkeypatch.setattr(rag, "answer_question", down)
    assert client.post("/chat", json={"message": "Recommend a film"}).status_code == 503


def test_chat_rejects_blank_message(client):
    assert client.post("/chat", json={"message": "   "}).status_code == 422


def test_get_movie_returns_404_for_unknown_id(client):
    assert client.get("/movies/1").json()["title"] == "Inception"
    assert client.get("/movies/999").status_code == 404