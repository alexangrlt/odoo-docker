"""Minimal .env loader and config helpers for Odoo XML-RPC scripts (stdlib only)."""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_dotenv(env_path: Path | None = None) -> None:
    """Load KEY=VALUE pairs from .env into os.environ without overriding existing vars."""
    path = env_path or (REPO_ROOT / ".env")
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


def get_config(env_var: str, cli_value: str | None = None, default: str | None = None) -> str:
    """Return CLI value, environment variable, default, or exit with a clear message."""
    val = cli_value or os.environ.get(env_var) or default
    if not val:
        raise SystemExit(
            f"Configuration manquante : definis {env_var} dans .env (voir .env.example) "
            f"ou passe l'argument CLI correspondant."
        )
    return val


def resolve_path(raw_path: str) -> Path:
    """Expand ~ and resolve relative paths against the repository root."""
    p = Path(os.path.expanduser(raw_path))
    if not p.is_absolute():
        p = REPO_ROOT / p
    return p
