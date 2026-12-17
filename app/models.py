from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import Column, Float, ForeignKey, Integer, String, Table, Text


class Base(DeclarativeBase):
    pass


movie_genres = Table(
    "movie_genres",
    Base.metadata,
    Column("movie_id", ForeignKey("movies.movie_id"), primary_key=True),
    Column("genre_id", ForeignKey("genres.genre_id"), primary_key=True),
)


class MovieDB(Base):
    __tablename__ = "movies"

    movie_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False, index=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    overview: Mapped[str | None] = mapped_column(Text, nullable=True)
    director: Mapped[str | None] = mapped_column(String, nullable=True, index=True)
    actors: Mapped[str | None] = mapped_column(String, nullable=True)

    genres: Mapped[list["GenreDB"]] = relationship(
        secondary=movie_genres, back_populates="movies", lazy="selectin"
    )
    rating: Mapped["RatingDB | None"] = relationship(
        back_populates="movie", uselist=False, lazy="selectin"
    )


class GenreDB(Base):
    __tablename__ = "genres"

    genre_id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False, unique=True)

    movies: Mapped[list["MovieDB"]] = relationship(
        secondary=movie_genres, back_populates="genres"
    )


class RatingDB(Base):
    __tablename__ = "ratings"

    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.movie_id"), primary_key=True)
    avg_rating: Mapped[float] = mapped_column(Float, nullable=False)
    num_votes: Mapped[int] = mapped_column(Integer, nullable=False)

    movie: Mapped["MovieDB"] = relationship(back_populates="rating")