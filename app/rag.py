from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.exceptions import OutputParserException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
import logging

from app.models import GenreDB, MovieDB, RatingDB
from app.schemas import Intent, MovieRead, ParsedQuery

logger = logging.getLogger(__name__)

MAX_HISTORY_TURNS = 5

MAX_RESULTS = 10
MIN_VOTES = 50 
MAX_OVERVIEW_CHARS = 300 

UNKNOWN_ANSWER = (
    "I can help with movies: ask me for recommendations (e.g. 'action movies from 2010'), "
    "about a specific film, or about a director's or actor's work."
)

PARSE_PROMPT = """You extract search parameters from questions about movies.

Return JSON with:
- intent: "recommend" (suggest movies), "movie_info" (about one named movie),
  "by_person" (movies by a director or actor), or "unknown" (not about movies)
- title: the movie's title, only for movie_info
- genres: zero or more of exactly these names: {genres}
- year: a four-digit release year, if given
- director, actor: a person's full name, if given

Only include what the question mentions. Do not guess."""

ANSWER_PROMPT = (
    "You are a helpful movie assistant named Dagda. You are given movies retrieved from a movie database. "
    "Answer using only those movies: mention titles, years, directors and ratings (out of 10) where helpful. "
    "If no movies were found, say so and suggest broadening the search. "
    "Never add facts about movies that are not in the provided list."
)


query_parser = ChatOllama(
    model="qwen3:4b-instruct",
    num_ctx=3072,
    keep_alive="30m",
    temperature=0,
).with_structured_output(ParsedQuery)

llm = ChatOllama(
    model="qwen3:4b-instruct",
    num_ctx=3072,
    keep_alive="30m",
    temperature=0.3,
    top_k=20,
    top_p=0.8,
    num_predict=512,
)


def get_genre_names(db: Session) -> list[str]:
    return list(db.scalars(select(GenreDB.name).order_by(GenreDB.name)))


def parse_query(question: str, genre_names: list[str], history: list[dict]) -> ParsedQuery:
    content = question
    if history:
        earlier = "\n".join(turn["question"] for turn in history[-MAX_HISTORY_TURNS:])
        content = f"Earlier questions:\n{earlier}\n\nCurrent question: {question}"

    messages = [
        SystemMessage(content=PARSE_PROMPT.format(genres=", ".join(genre_names))),
        HumanMessage(content=content),
    ]

    try:
        query = query_parser.invoke(messages)
    except OutputParserException as e:
        logger.warning(f"Could not parse question: {e}")
        return ParsedQuery()

    known = {name.lower(): name for name in genre_names}
    query.genres = [known[g.lower()] for g in query.genres if g.lower() in known]
    return query


def get_relevant_movies(db: Session, query: ParsedQuery, limit: int = MAX_RESULTS) -> list[MovieRead]:
    if query.intent is Intent.UNKNOWN and not query.has_filters():
        return []

    stmt = select(MovieDB).outerjoin(MovieDB.rating)
    if query.title:
        stmt = stmt.where(MovieDB.title.icontains(query.title, autoescape=True))
    if query.year:
        stmt = stmt.where(MovieDB.year == query.year)
    if query.director:
        stmt = stmt.where(MovieDB.director.icontains(query.director, autoescape=True))
    if query.actor:
        stmt = stmt.where(MovieDB.actors.icontains(query.actor, autoescape=True))
    for genre in query.genres:
        stmt = stmt.where(MovieDB.genres.any(func.lower(GenreDB.name) == genre.lower()))

    if query.intent is Intent.MOVIE_INFO and query.title:
        exact = func.lower(MovieDB.title) == query.title.lower()
        stmt = stmt.order_by(exact.desc(), RatingDB.num_votes.desc().nulls_last())
        limit = min(limit, 3)
    else:
        if query.intent is Intent.RECOMMEND:
            stmt = stmt.where(RatingDB.num_votes >= MIN_VOTES)
        stmt = stmt.order_by(RatingDB.avg_rating.desc().nulls_last(), RatingDB.num_votes.desc().nulls_last())

    return [MovieRead.model_validate(movie) for movie in db.scalars(stmt.limit(limit))]


def format_context(movies: list[MovieRead]) -> str:
    entries = []
    for i, m in enumerate(movies, 1):
        rating = f"{m.rating.avg_rating}/10 ({m.rating.num_votes} votes)" if m.rating else "no rating"
        entries.append(
            f"[{i}] {m.title} ({m.year or 'year unknown'})\n"
            f"Director: {m.director or 'unknown'} | Genres: {', '.join(m.genres) or 'unknown'} | Rating: {rating}\n"
            f"Starring: {', '.join(m.actors) or 'unknown'}\n"
            f"Plot: {(m.overview or 'not available')[:MAX_OVERVIEW_CHARS]}"
        )
    return "\n\n".join(entries)


def build_messages(history: list[dict], context: str, question: str) -> list:
    messages = [SystemMessage(content=ANSWER_PROMPT)]

    for turn in history[-MAX_HISTORY_TURNS:]:
        messages.append(HumanMessage(content=turn["question"]))
        messages.append(AIMessage(content=turn["answer"]))

    parts = [f"Movies from the database:\n{context or 'None found.'}", f"Question: {question}"]
    messages.append(HumanMessage(content="\n\n".join(parts)))
    return messages


def answer_question(db: Session, question: str, history: list[dict]) -> tuple[ParsedQuery, list[MovieRead], str]:
    query = parse_query(question, get_genre_names(db), history)
    logger.info(f"Parsed {question!r} -> {query.model_dump(mode='json', exclude_defaults=True)}")

    if query.intent is Intent.UNKNOWN:
        return query, [], UNKNOWN_ANSWER

    movies = get_relevant_movies(db, query)
    logger.info(f"Retrieved {len(movies)} movies")

    messages = build_messages(history, format_context(movies), question)
    answer = llm.invoke(messages).content.strip()
    return query, movies, answer