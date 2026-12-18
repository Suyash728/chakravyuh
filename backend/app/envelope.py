"""Response envelope used by every route and error handler: {success, data, error}."""

from __future__ import annotations

from typing import Any


def ok(data: Any = None) -> dict[str, Any]:
    """Return a standard success envelope."""
    return {"success": True, "data": data, "error": None}


def fail(msg: str) -> dict[str, Any]:
    """Return a standard error envelope."""
    return {"success": False, "data": None, "error": msg}
