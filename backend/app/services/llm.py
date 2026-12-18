"""3-tier OpenAI-compatible LLM router with TTL cache, mock mode, and Privacy Mode.

Tier 1 Groq (3 s timeout) -> Tier 2 Gemini -> Tier 3 local vLLM (:8001/v1).
PRIVACY_MODE=1 or privacy_mode=True routes strictly to local vLLM.
LLM_MOCK=1 returns deterministic canned replies without network calls.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from functools import cache
from typing import Any

from openai import OpenAI, OpenAIError

_TRUE = {"1", "true", "yes", "on"}
CLOUD_TIERS = {"groq", "gemini"}
DEFAULT_PREMIUM_MODEL = "gemini-3.8-flash"
_CACHE_MAX = 256
_cache: OrderedDict[str, tuple[float, LLMResult]] = OrderedDict()
_cache_lock = threading.Lock()


def env_flag(name: str) -> bool:
    """Return True when an environment variable holds a truthy flag value."""
    return os.environ.get(name, "").strip().lower() in _TRUE


@dataclass(frozen=True)
class Tier:
    name: str
    base_url: str
    key_env: str
    model: str
    timeout: float


@dataclass
class LLMResult:
    text: str
    tier: str
    model: str
    ms: int
    message: Any = None
    external_bytes_sent: int = 0


class AllTiersFailed(RuntimeError):
    """Raised when every configured LLM tier fails or lacks credentials."""


def _tiers() -> dict[str, Tier]:
    e = os.environ.get
    return {
        "groq": Tier(
            "groq",
            "https://api.groq.com/openai/v1",
            "GROQ_API_KEY",
            e("GROQ_MODEL", "openai/gpt-oss-120b"),
            float(e("GROQ_TIMEOUT", "3")),
        ),
        "gemini": Tier(
            "gemini",
            "https://generativelanguage.googleapis.com/v1beta/openai/",
            "GEMINI_API_KEY",
            e("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            20.0,
        ),
        "local": Tier(
            "local",
            e("VLLM_BASE_URL", "http://localhost:8001/v1"),
            "VLLM_API_KEY",
            e("VLLM_MODEL", "nvidia/Qwen3-14B-NVFP4"),
            120.0,
        ),
    }


def premium_model() -> str:
    """Return the configured high-capability Gemini model for code remediation diffs."""
    return os.environ.get("GEMINI_PREMIUM_MODEL") or DEFAULT_PREMIUM_MODEL


@cache
def _client(base_url: str, key: str, timeout: float) -> OpenAI:
    return OpenAI(base_url=base_url, api_key=key, timeout=timeout, max_retries=0)


def tier_order(privacy_mode: bool = False) -> tuple[str, ...]:
    """Return ordered tier names respecting Privacy Mode."""
    if privacy_mode or env_flag("PRIVACY_MODE"):
        return ("local",)
    return ("groq", "gemini", "local")


def _cache_key(
    messages: list[dict[str, Any]],
    order: tuple[str, ...],
    model: str | None,
    kwargs: dict[str, Any],
) -> str:
    norm = [{**m, "content": " ".join(str(m.get("content", "")).split())} for m in messages]
    blob = json.dumps([norm, order, model, kwargs], sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


def _cache_get(key: str) -> LLMResult | None:
    with _cache_lock:
        hit = _cache.get(key)
        if hit is None:
            return None
        expires, result = hit
        if expires < time.monotonic():
            del _cache[key]
            return None
        _cache.move_to_end(key)
        return result


def _cache_put(key: str, result: LLMResult, ttl: float) -> None:
    with _cache_lock:
        _cache[key] = (time.monotonic() + ttl, result)
        _cache.move_to_end(key)
        while len(_cache) > _CACHE_MAX:
            _cache.popitem(last=False)


def cache_clear() -> None:
    """Clear the in-memory LLM response cache."""
    with _cache_lock:
        _cache.clear()


def chat(
    messages: list[dict[str, Any]],
    *,
    privacy_mode: bool = False,
    tiers: tuple[str, ...] | None = None,
    model: str | None = None,
    **kwargs: Any,
) -> LLMResult:
    """Return the first successful completion across configured tiers."""
    if env_flag("LLM_MOCK"):
        last = str(messages[-1].get("content", "")) if messages else ""
        return LLMResult(f"[mock] {last[:80]}", "mock", "mock", 0, external_bytes_sent=0)

    privacy_enforced = privacy_mode or env_flag("PRIVACY_MODE")
    order = ("local",) if privacy_enforced else (tiers or tier_order(False))
    ttl = float(os.environ.get("LLM_CACHE_TTL", "300"))
    key = _cache_key(messages, order, model, kwargs) if ttl > 0 else ""
    if key and (hit := _cache_get(key)) is not None:
        return hit

    errors: list[str] = []
    all_tiers = _tiers()
    for name in order:
        if privacy_enforced and name in CLOUD_TIERS:
            errors.append(f"{name}: blocked by privacy_mode")
            continue
        tier = all_tiers[name]
        api_key = os.environ.get(tier.key_env) or ("EMPTY" if name == "local" else "")
        if not api_key:
            errors.append(f"{name}: no {tier.key_env}")
            continue
        call_kwargs = dict(kwargs)
        if name == "local" and not env_flag("LOCAL_THINKING"):
            call_kwargs.setdefault(
                "extra_body", {"chat_template_kwargs": {"enable_thinking": False}}
            )
        start = time.perf_counter()
        try:
            resp = _client(tier.base_url, api_key, tier.timeout).chat.completions.create(
                model=model or tier.model, messages=messages, **call_kwargs
            )
        except OpenAIError as exc:
            errors.append(f"{name}: {type(exc).__name__}: {exc}"[:200])
            continue
        msg = resp.choices[0].message
        content = msg.content or ""
        ext_bytes = (
            len(json.dumps(messages, ensure_ascii=False, default=str).encode("utf-8"))
            + len(content.encode("utf-8"))
            if name in CLOUD_TIERS
            else 0
        )
        result = LLMResult(
            content,
            name,
            model or tier.model,
            int((time.perf_counter() - start) * 1000),
            msg,
            external_bytes_sent=ext_bytes,
        )
        if key:
            _cache_put(key, result, ttl)
        return result
    raise AllTiersFailed("; ".join(errors))
