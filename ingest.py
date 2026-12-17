import csv
import json
import sys
from pathlib import Path

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import engine
from app.models import Base, GenreDB, MovieDB, RatingDB

csv.field_size_limit(2**31 - 1)

def load_credits(credits_csv: Path, top_cast: int) -> dict[int, tuple[str | None, str]]:
    credits = {}
    with open(credits_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cast = sorted(json.loads(row["cast"]), key=lambda c: c["order"])[:top_cast]
            director = next(
                (c["name"] for c in json.loads(row["crew"]) if c["job"] == "Director"), None
            )
            credits[int(row["movie_id"])] = (director, " , ".join(c["name"] for c in cast))
    return credits

def ingest(movies_csv: Path, credits_csv: Path, engine: Engine, top_cast: int = 5) -> int:
    credits = load_credits(credits_csv, top_cast)

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    genres: dict[int, GenreDB] = {}
    with Session(engine) as db, open(movies_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            movie_id = int(row["id"])
            director, actors = credits.get(movie_id, (None, None))
            date = row["release_date"]
            movie = MovieDB(
                movie_id=movie_id,
                title=row["title"],
                year=int(date[:4]) if date else None,
                overview=row["overview"] or None,
                director=director,
                actors=actors,
            )
            for g in json.loads(row["genres"]):
                if g["id"] not in genres:
                    genres[g["id"]] = GenreDB(genre_id=g["id"], name=g["name"])
                if genres[g["id"]] not in movie.genres:
                    movie.genres.append(genres[g["id"]])
            if int(row["vote_count"]) > 0:  # skip unrated movies
                movie.rating = RatingDB(
                    avg_rating=float(row["vote_average"]), num_votes=int(row["vote_count"])
                )
            db.add(movie)
        db.commit()
        return db.scalar(select(func.count()).select_from(MovieDB))

def main() -> None:
    settings = get_settings()
    movies_csv = settings.data_dir / "tmdb_5000_movies.csv"
    credits_csv = settings.data_dir / "tmdb_5000_credits.csv"
    for path in (movies_csv, credits_csv):
        if not path.is_file():
            sys.exit(f"Missing {path}. Download the TMDB 5000 CSVs from Kaggle into {settings.data_dir}/")

    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    count = ingest(movies_csv, credits_csv, engine, settings.top_cast)
    print(f"Loaded {count} movies into {settings.database_path}")


if __name__ == "__main__":
    main()