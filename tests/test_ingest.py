import csv
import json
from sqlalchemy.orm import Session
from app.database import make_engine
from app.models import MovieDB
from ingest import ingest

def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def test_ingest_loads_fields(tmp_path):
    movies_csv, credits_csv = tmp_path / "movies.csv", tmp_path / "credits.csv"
    write_csv(movies_csv, [{
        "id": 1, "title": "Film A", "release_date": "2010-07-16", "overview": "test", 
        "genres": json.dumps([{"id": 28, "name": "Action"}]), "vote_average": 8.0, "vote_count": 100,
    }])

    write_csv(credits_csv, [{
        "movie_id": 1, "title": "Film A",
        "cast": json.dumps([{"name": "Actor", "order": 1}, {"name": "Actor 2", "order": 0}]),
        "crew": json.dumps([{"name": "Director", "job": "Director"}]),
    }])

    engine = make_engine(tmp_path / "test.db")

    assert ingest(movies_csv, credits_csv, engine) == 1

    with Session(engine) as db:
        movie = db.get(MovieDB, 1)
        assert (movie.title, movie.year, movie.overview) == ("Film A", 2010 , "test")
        assert movie.director == "Director"
        assert movie.actors == "Actor 2, Actor"
        assert [g.name for g in movie.genres] == ["Action"]
        assert movie.rating.avg_rating == 8.0