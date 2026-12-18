"""Per-IP rate limiting via slowapi."""

from __future__ import annotations

import os

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)


def rate_limit() -> str:
    """Return the configured per-IP rate limit string."""
    return os.environ.get("RATE_LIMIT", "30/minute")
