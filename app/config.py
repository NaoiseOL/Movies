from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_path: Path = Path("data/movies.db")
    data_dir: Path = Path("data")
    top_cast: int = 5


@lru_cache
def get_settings() -> Settings:
    return Settings()