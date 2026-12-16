"""Configuration from environment variables (ARCHITECTURE.md, D3/D11)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DEFAULT_DB_PATH = "todo.db"


@dataclass(frozen=True)
class Config:
    host: str
    port: int
    db_path: str


def _parse_port(raw: str) -> int:
    value = raw.strip()
    if value == "":
        return DEFAULT_PORT
    if not (value.isascii() and value.isdigit()):
        raise ValueError(f"invalid TODO_PORT: {raw}")
    port = int(value)
    if port > 65535:
        raise ValueError(f"invalid TODO_PORT: {raw}")
    return port


def load_config(environ: Mapping[str, str]) -> Config:
    """Pure function: raises ValueError on an invalid value."""
    return Config(
        host=environ.get("TODO_HOST") or DEFAULT_HOST,
        port=_parse_port(environ.get("TODO_PORT", "")),
        db_path=environ.get("TODO_DB_PATH") or DEFAULT_DB_PATH,
    )
