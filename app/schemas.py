from typing import Annotated
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

TitleStr = Annotated[str, StringConstraints(min_length=1, max_length=300)]


class RatingRead(BaseModel):
    avg_rating: float
    num_votes: int

    model_config = ConfigDict(from_attributes=True)


class MovieRead(BaseModel):
    movie_id: int
    title: TitleStr
    year: int | None = None
    overview: str | None = None
    director: str | None = None
    actors: list[str] = Field(default_factory=list)
    genres: list[str] = Field(default_factory=list)
    rating: RatingRead | None = None

    model_config = ConfigDict(from_attributes=True)

    @field_validator("actors", mode="before")
    @classmethod
    def split_actors(cls, value):
        if isinstance(value, str):
            return [name.strip() for name in value.split(",") if name.strip()]
        return value or []

    @field_validator("genres", mode="before")
    @classmethod
    def genre_names(cls, value):
        return [getattr(genre, "name", genre) for genre in value or []]

class Intent(str, Enum):
    RECOMMEND = "recommend"
    MOVIE_INFO = "movie_info"
    BY_PERSON = "by_person"
    UNKNOWN = "unknown"

class ParsedQuery(BaseModel):
    intent: Intent = Intent.UNKNOWN
    title: str | None = None
    genres: list[str] = Field(default_factory=list)
    year: int | None = None
    director: str | None = None
    actor: str | None = None

    def has_filters(self) -> bool:
        return any([self.title, self.genres, self.years, self.directors, self.actor])