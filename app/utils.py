"""Small formatting/parsing helpers."""
from __future__ import annotations


def to_int(value: object, default: int = 0) -> int:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return default


def human_bytes(num: object) -> str:
    n = float(to_int(num))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def is_disabled(row: dict) -> bool:
    return str(row.get("disabled", "false")).lower() in ("true", "yes")
