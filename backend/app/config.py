"""Process configuration. Secrets come from the environment, never from source."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from .contracts import Principal


def _fixtures_dir() -> Path:
    """Repo layout: project/fixtures. Container layout: /app/fixtures. Both are checked."""
    here = Path(__file__).resolve()
    for candidate in (here.parents[1] / "fixtures", here.parents[2] / "fixtures"):
        if candidate.is_dir():
            return candidate
    return here.parents[2] / "fixtures"


FIXTURES_DIR = _fixtures_dir()


@dataclass(frozen=True)
class Settings:
    database_url: str
    auth_keys: dict[str, Principal] = field(default_factory=dict)
    write_deadline_seconds: float = 2.0
    max_retries: int = 2
    fixtures_dir: Path = FIXTURES_DIR

    @classmethod
    def from_env(cls) -> "Settings":
        keys = json.loads(os.environ["AUTH_KEYS"])
        if not isinstance(keys, dict) or not keys:
            raise ValueError("AUTH_KEYS must be a non-empty object")
        if any(len(key) < 32 or key.startswith("replace-") for key in keys):
            raise ValueError("Every API key must be random and at least 32 characters")
        return cls(
            database_url=os.environ["DATABASE_URL"],
            auth_keys={key: Principal.model_validate(value) for key, value in keys.items()},
            write_deadline_seconds=float(os.getenv("WRITE_DEADLINE_SECONDS", "2.0")),
            max_retries=int(os.getenv("MAX_RETRIES", "2")),
        )
