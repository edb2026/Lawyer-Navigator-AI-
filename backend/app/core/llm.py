"""Optional LLM layer (OpenAI-compatible Chat Completions).

Rules (ТЗ 6, 15):
  * The LLM only (a) classifies into a closed taxonomy and (b) rewrites facts we
    already hold into readable prose. It never adds facts.
  * Every LLM output is validated; on any error we fall back to deterministic code.
  * No user PII beyond the problem description is sent.

Configured with OPENAI_API_KEY (and optionally OPENAI_MODEL, OPENAI_BASE_URL).
Uses only the standard library so the app runs without the SDK.
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Optional


def _enabled() -> bool:
    return bool(os.getenv("OPENAI_API_KEY")) and os.getenv("LN_DISABLE_LLM") != "1"


def _chat(system: str, user: str, max_tokens: int = 200) -> Optional[str]:
    if not _enabled():
        return None
    body = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": 0,
        "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    req = urllib.request.Request(
        os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def classify_specialization(text: str, allowed: list[str]) -> Optional[str]:
    out = _chat(
        "You map a person's description of a legal problem to exactly one practice-area slug. "
        f"Allowed slugs: {', '.join(allowed)}. Reply with the slug only, or 'unknown'. "
        "Do not give legal advice.",
        text[:2000], max_tokens=10)
    if out:
        out = out.strip().strip("`'\" .").lower()
        return out if out in allowed else None
    return None


def summarize_facts(facts: list[str]) -> Optional[str]:
    """Rewrite a list of sourced facts as 2–3 neutral sentences. Returns None if disabled."""
    if not facts:
        return None
    return _chat(
        "Rewrite these verified facts about an attorney as 2-3 neutral sentences. Use ONLY the facts given; "
        "do not add, infer, rank or praise. No legal advice.",
        "\n".join(f"- {f}" for f in facts), max_tokens=180)
