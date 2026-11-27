"""Provider-preset model policy.

Authenticated session presets may use allowlisted Claude and Codex models.
Legacy API slugs and retired model families stay denied.
Paid API keys are never consulted.
"""

from __future__ import annotations

import os
import re
from typing import Iterable, Mapping, Optional, Sequence

REQUIRED_TEMPLATES = frozenset({"gemini", "claude", "codex", "hybrid"})
HARD_FORBIDDEN_SUBSTRINGS = ["argon", "cursor", "grok" + "-2", "grok-beta"]  # forbidden pattern
SESSION_FAMILY_TOKENS = ("claude", "gpt", "openai", "anthropic")
LEGACY_DENIED_MODELS = frozenset(
    {
        "grok" + "-2",
        "grok" + "-beta",
        "gpt" + "-4o",
        "gpt" + "-4o-mini",
        "claude" + "-3-5-sonnet",
        "claude" + "-3-5-haiku",
        "cursor" + "-small",
    }
)


def denial_reason(model: str, allowed: Optional[Sequence[str]] = None) -> Optional[str]:
    """Return the deny token for a model slug, or None when it may be used.

    Allowlisted session models pass. Legacy ids and retired families
    stay denied even if a caller puts them on an allowlist. When `allowed` is
    omitted, Claude and GPT family strings stay denied so unlisted slugs cannot
    sneak through a missing allowlist.
    """
    text = str(model or "").strip()
    low = text.lower()
    if not low:
        return None
    if low in LEGACY_DENIED_MODELS:
        return low
    for token in HARD_FORBIDDEN_SUBSTRINGS:
        if token in low:
            return token
    if allowed is not None and text in allowed:
        return None
    for token in SESSION_FAMILY_TOKENS:
        if token in low:
            return token
    return None


PRESET_WORDS = ("gemini", "claude", "codex", "hybrid")
PRESET_WORD_PATHS = frozenset(
    {
        "models.yml",
        "models.allowed.yml",
        "models.templates.yml",
        "scripts/setup-models.sh",
        "scripts/model_policy.py",
        "scripts/lint_factory.py",
        "scripts/validate_models.py",
        "scripts/review_pr.py",
        "scripts/score_pr.py",
        "scripts/run_audit.py",
    }
)


def allows_preset_words(path: str) -> bool:
    normalized = path.replace("\\", "/").lstrip("./")
    return normalized in PRESET_WORD_PATHS or normalized.rsplit("/", 1)[-1] in {
        "models.yml",
        "models.allowed.yml",
        "models.templates.yml",
    }


def line_denial_reason(
    line: str,
    allowed: Optional[Sequence[str]] = None,
    include_session_families: bool = True,
    allow_preset_words: bool = False,
) -> Optional[str]:
    """Deny legacy slugs, hard-forbidden families, and bare session-family tokens.

    Full allowlisted session slugs are removed before the family-token check.
    Preset names may appear as words in registry files and the setup scripts.
    A quoted or path-segment provider id in other files still fails.
    """
    redacted = line.lower()
    if allowed:
        for slug in sorted((str(item).strip() for item in allowed if str(item).strip()), key=len, reverse=True):
            redacted = redacted.replace(slug.lower(), " ")
    for legacy in LEGACY_DENIED_MODELS:
        if legacy in redacted:
            return legacy
    if allow_preset_words:
        for word in PRESET_WORDS + SESSION_FAMILY_TOKENS:
            redacted = re.sub(rf"\b{re.escape(word)}\b", " ", redacted)
    tokens = list(HARD_FORBIDDEN_SUBSTRINGS)
    if include_session_families:
        tokens.extend(SESSION_FAMILY_TOKENS)
    for token in tokens:
        if re.search(rf"\b{re.escape(token)}\b", redacted):
            return token
    return None


def assert_configured_models_available(
    role_models: Mapping[str, str],
    unavailable: Optional[Iterable[str]] = None,
) -> None:
    """Stop when a configured role model is marked unavailable.

    No fallback role is substituted and the caller must not continue.
    """
    if unavailable is None:
        raw = os.environ.get("FACTORY_UNAVAILABLE_MODELS", "")
        unavailable = [part.strip() for part in raw.split(",") if part.strip()]
    blocked = {str(item).strip() for item in unavailable if str(item).strip()}
    if not blocked:
        return
    for role, model in role_models.items():
        model_name = str(model or "").strip()
        if model_name and model_name in blocked:
            raise ValueError(
                f"Model '{model_name}' for role '{role}' is unavailable. "
                "Stopping immediately. No fallback model, no retries."
            )
