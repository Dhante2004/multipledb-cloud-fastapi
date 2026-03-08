from dataclasses import dataclass
import os
from dotenv import load_dotenv


def load_env() -> None:
    """Load .env into process environment (if present)."""
    load_dotenv()


def _to_bool(value: str | None, default: bool = False) -> bool:
    """Convert env string to bool."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class Settings:
    """Simple settings container."""

    app_env: str
    api_key: str
    api_key_enabled: bool

    postgres_url: str | None
    tidb_url: str | None
    mongo_url: str | None
    redis_url: str | None

    neo4j_uri: str | None
    neo4j_user: str | None
    neo4j_password: str | None


def get_settings() -> Settings:
    """Read settings from environment variables."""
    return Settings(
        app_env=os.getenv("APP_ENV", "local"),
        api_key=os.getenv("API_KEY", "supersecret"),
        api_key_enabled=_to_bool(os.getenv("API_KEY_ENABLED"), default=False),
        postgres_url=os.getenv("POSTGRES_URL"),
        tidb_url=os.getenv("TIDB_URL"),
        mongo_url=os.getenv("MONGO_URL"),
        redis_url=os.getenv("REDIS_URL"),
        neo4j_uri=os.getenv("NEO4J_URI"),
        neo4j_user=os.getenv("NEO4J_USER"),
        neo4j_password=os.getenv("NEO4J_PASSWORD"),
    )