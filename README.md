# Movie Agent

REST API that answers questions about movies using a SQLite database (TMDB 5000) and a local LLM (Qwen3 4B via Ollama).

## Setup

Requires Python 3.11+ and [Ollama](https://ollama.com).

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
ollama pull qwen3:4b-instruct
```

Download `tmdb_5000_movies.csv` and `tmdb_5000_credits.csv` from [Kaggle](https://www.kaggle.com/datasets/tmdb/tmdb-movie-metadata) into a `data/` folder, then:

```bash
python ingest.py
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

## Endpoints

- `POST /chat`: ask a question; send back `session_id` for follow-ups
- `DELETE /sessions/{session_id}`: clear conversation history
- `GET /movies`: search by title, genre, year, director or actor (no LLM)
- `GET /movies/{movie_id}`: get one movie
- `GET /health`: health check

## Example

```bash
curl -X POST localhost:8000/chat -H "Content-Type: application/json" \
  -d '{"message": "Tell me about Inception"}'
```

Response:

```json
{
    "session_id": "164494f9-0a76-445e-89c4-3caeb82df7fd",
    "answer": "Inception (2010), directed by Christopher Nolan, is an adventure, action, thriller, science fiction, and mystery film with a rating of 8.1/10 based on 13,752 votes. It stars Leonardo DiCaprio, Joseph Gordon-Lev_itt, Ellen Page, Tom Hardy, and Ken Watanabe. The plot follows Cobb, a skilled thief who infiltrates the subconscious of his targets to perform a complex task known as \"inception.\"",
    "intent": "movie_info",
    "query": {
        "intent": "movie_info",
        "title": "Inception",
        "genres": [],
        "year": null,
        "director": null,
        "actor": null
    },
    "movies": [
        {
            "movie_id": 27205,
            "title": "Inception",
            "year": 2010,
            "overview": "Cobb, a skilled thief who commits corporate espionage by infiltrating the subconscious of his targets is offered a chance to regain his old life as payment for a task considered to be impossible: \"inception\", the implantation of another person's idea into a target's subconscious.",
            "director": "Christopher Nolan",
            "actors": ["Leonardo DiCaprio", "Joseph Gordon-Levitt", "Ellen Page", "Tom Hardy", "Ken Watanabe"],
            "genres": ["Adventure", "Action", "Thriller", "Science Fiction", "Mystery"],
            "rating": {"avg_rating": 8.1, "num_votes": 13752}
        }
    ]
}
```

## Approach

1. **Parse:** the LLM turns the question into an intent and search filters (genre, year, title, director, actor).
2. **Retrieve:** the filters are used to query SQLite. The LLM never writes SQL.
3. **Answer:** the LLM writes a reply using only the retrieved movies.

The response includes the movies used, so answers can be checked against the data.

## Tests

```bash
python -m pytest -v
```

The LLM is mocked, so tests run without Ollama.

## Limitations

- The dataset only goes up to the mid-2010s.
- Slow on CPU (two LLM calls per request).
- Conversation history is kept in memory and lost on restart.