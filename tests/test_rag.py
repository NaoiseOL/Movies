from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage
from app import rag
from app.schemas import Intent, ParsedQuery

class FakeLLM:
    def __init__(self, result):
        self.result = result
        self.messages = None

    def invoke(self, messages):
        self.messages = messages
        if isinstance(self.result, Exception):
            raise self.result
        return self.result

def test_reccommend_filters(db):
    query = ParsedQuery(intent=Intent.RECOMMEND, genres=["Action"], year=2010)
    assert [m.title for m in rag.get_relevant_movies(db, query)] == ["Inception"]

def test_by_person_finds_director_films(db):
    query = ParsedQuery(intent=Intent.BY_PERSON, director="Nolan")
    assert [m.title for m in rag.get_relevant_movies(db, query)] == ["The Dark Knight", "Inception"]

def test_unparseable_question_falls_back_to_unknown(monkeypatch):
    monkeypatch.setattr(rag, "query_parser", FakeLLM(OutputParserException("bad json")))
    assert rag.parse_query("hello", [], []).intent is Intent.UNKNOWN


def test_answer_is_generated_from_retrieved_movies(db, monkeypatch):
    monkeypatch.setattr(rag, "query_parser", FakeLLM({"intent": "movie_info", "title": "Inception"}))
    fake_llm = FakeLLM(AIMessage(content="Inception is a 2010 film by Christopher Nolan."))
    monkeypatch.setattr(rag, "llm", fake_llm)

    query, movies, answer = rag.answer_question(db, "Tell me about Inception", [])

    assert query.intent is Intent.MOVIE_INFO
    assert movies[0].title == "Inception"
    assert "Christopher Nolan" in fake_llm.messages[-1].content
    assert answer == "Inception is a 2010 film by Christopher Nolan."