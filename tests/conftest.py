import pytest
from sqlalchemy.orm import Session

from app.database import make_engine
from app.models import Base, GenreDB, MovieDB, RatingDB

@pytest.fixture
def db(tmp_path):
    engine = make_engine(tmp_path / "test.db")
    Base.metadata.create_all(engine)
    action, drama = GenreDB(genre_id=1, name="Action"), GenreDB(genre_id=2, name="Drama")

    with Session(engine) as session:
        session.add_all([
            MovieDB(movie_id=1, title="Inception", year=2010, director="Christopher Nolan",
                    actors="Leonardo DiCaprio, Tom Hardy", genres=[action],
                    rating=RatingDB(avg_rating=8.1, num_votes=10000)),
            MovieDB(movie_id=2, title="The Dark Knight", year=2008, director="Christopher Nolan",
                    actors="Christian Bale", genres=[action, drama],
                    rating=RatingDB(avg_rating=8.2, num_votes=9000)),
            MovieDB(movie_id=3, title="Obscure Film", year=2010, genres=[action],
                    rating=RatingDB(avg_rating=9.5, num_votes=3)),
        ])
        session.commit()
        yield session