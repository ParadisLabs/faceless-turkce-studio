"""Identity guards for the Turkish True Crime studio.

Two things must never drift again:
  * the language (Turkish output, not English text under a Turkish name);
  * the editorial identity (evidence-led true crime, not a parody story arc).

The checks are deliberately blunt and cheap: they catch a wrong-language
script before it is narrated, and they let a caller assert the studio id.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List

import config

TURKISH_CHARS = set("çğıöşüÇĞİÖŞÜâîû")
TURKISH_STOPWORDS = {
    "bir", "ve", "bu", "ile", "için", "olarak", "daha", "sonra", "değil",
    "olan", "gibi", "kadar", "ama", "çok", "yok", "var", "şu", "da", "de",
}
ENGLISH_STOPWORDS = {
    "the", "and", "of", "was", "that", "with", "from", "were", "this", "have",
}


def language_errors(text: str) -> List[str]:
    """Return reasons why `text` does not read as Turkish (empty list = fine)."""
    words = str(text or "").lower().split()
    if len(words) < 6:
        return ["text is too short to check the language"]
    turkish_hits = sum(1 for w in words if set(w) & TURKISH_CHARS)
    stop_hits = sum(1 for w in words if w.strip(".,;:!?()'\"") in TURKISH_STOPWORDS)
    english_hits = sum(1 for w in words if w.strip(".,;:!?()'\"") in ENGLISH_STOPWORDS)
    errors: List[str] = []
    if english_hits >= max(3, len(words) // 8) and turkish_hits < len(words) // 20:
        errors.append("narration reads as English, not Turkish")
    if turkish_hits == 0 and stop_hits == 0:
        errors.append("no Turkish characters or words found")
    return errors


def script_errors(script: Any) -> List[str]:
    """Check every narration field of a Phase 3 script for Turkish output."""
    if not isinstance(script, dict):
        return ["script must be a JSON object"]
    errors: List[str] = []
    items = script.get("scenes")
    if not isinstance(items, list) or not items:
        return ["script has no scenes"]
    for number, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            errors.append(f"scene {number} must be an object")
            continue
        narration = str(item.get("narration") or item.get("text") or "")
        for problem in language_errors(narration):
            errors.append(f"scene {number}: {problem}")
    return errors


def assert_studio(studio_id: str) -> None:
    """Raise when a caller runs the Turkish studio under another identity."""
    if str(studio_id or "").strip() != config.STUDIO_ID:
        raise ValueError(
            f"identity mismatch: this repository is '{config.STUDIO_ID}', "
            f"not '{studio_id}'"
        )


def legacy_engine_allowed(env: Dict[str, str] = None) -> bool:
    """The parody story generator is off unless explicitly re-enabled.

    It produced 'Kereste Kıyısı' and the Brainrot Türkçe material, which are not
    this studio's identity. Its artifacts stay; its generator does not run.
    """
    import os

    source = os.environ if env is None else env
    value = str(source.get("LEGACY_PARODY_ENGINE_ENABLED", "")).strip().lower()
    return value in ("1", "true", "yes")


__all__ = [
    "language_errors", "script_errors", "assert_studio", "legacy_engine_allowed",
    "TURKISH_CHARS", "TURKISH_STOPWORDS",
]
