"""Series memory decisions, with a permanent archive instead of an overwrite.

A series is continued until it is finished, the operator asks for a new one, or
OpsHub starts a different series. Before a new arc begins, the previous state is
copied to memory/series/<slug>-<timestamp>.json, so series titles, characters,
recaps, cliffhangers and episode numbers are never lost.
"""
from __future__ import annotations

import datetime
import json
import os
import re
from typing import Any, Dict, Optional

from config import CASE_SERIES_STATE, LEGACY_SERIES_STATE, PROPOSED_SERIES


def normalized(title: Any) -> str:
    return re.sub(r"\s+", " ", str(title or "").strip().lower())


def plan(state: Optional[Dict[str, Any]], requested_title: str, limit: int,
         new_series: bool = False) -> Dict[str, Any]:
    """Decide whether the next write continues the arc or starts a new one."""
    limit = max(1, int(limit or 1))
    requested = str(requested_title or "").strip()
    if not state:
        return {"fresh": True, "episode": 1,
                "reason": "no series memory yet"}
    if new_series:
        return {"fresh": True, "episode": 1,
                "reason": "operator asked for a new series"}
    stored = str(state.get("series_title") or state.get("title") or "")
    if requested and normalized(requested) != normalized(stored):
        return {"fresh": True, "episode": 1,
                "reason": f"OpsHub started series '{requested}' instead of '{stored}'"}
    if state.get("finished"):
        return {"fresh": True, "episode": 1,
                "reason": "the previous series is complete"}
    number = int(state.get("episode_number") or 0)
    if number >= limit:
        return {"fresh": True, "episode": 1,
                "reason": f"the previous series reached {limit} episodes"}
    return {"fresh": False, "episode": number + 1,
            "reason": f"continuing '{stored}'"}


def load_case_series(memory_dir: str) -> Dict[str, Any]:
    """Read the persistent true-crime case series memory (never invents one)."""
    path = os.path.join(memory_dir, os.path.basename(CASE_SERIES_STATE))
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def record_case(memory_dir: str, *, case_title: str, episode_number: int,
                legal_status: str, source_ids: Any,
                now: Optional[datetime.datetime] = None) -> Dict[str, Any]:
    """Append one produced case to the series memory and return the new state.

    The memory records what was produced and under which legal status, so a
    later episode can never upgrade an allegation into a conviction.
    """
    title = str(case_title or "").strip()
    if not title:
        raise ValueError("case_title is required")
    state = load_case_series(memory_dir)
    cases = state.get("cases")
    if not isinstance(cases, list):
        cases = []
    stamp = (now or datetime.datetime.now(datetime.timezone.utc)).isoformat()
    cases.append({
        "case_title": title,
        "episode_number": int(episode_number or len(cases) + 1),
        "legal_status": str(legal_status or "unknown"),
        "source_ids": [str(s) for s in (source_ids or [])],
        "recorded_at": stamp,
    })
    state = {
        "studio": "true-crime",
        "language": "Turkish",
        "series_title": state.get("series_title") or PROPOSED_SERIES["title"],
        "episodes": len(cases),
        "cases": cases,
        "updated_at": stamp,
    }
    os.makedirs(memory_dir, exist_ok=True)
    path = os.path.join(memory_dir, os.path.basename(CASE_SERIES_STATE))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
    return state


def archive_legacy_arc(memory_dir: str, reason: str,
                       now: Optional[datetime.datetime] = None) -> Optional[str]:
    """Move the old parody arc out of the live slot and record the identity.

    The old arc file is copied under memory/series/legacy/ and then removed from
    the live path, so nothing is overwritten and no later run continues it.
    """
    live = os.path.join(memory_dir, os.path.basename(LEGACY_SERIES_STATE))
    archived = None
    if os.path.isfile(live):
        try:
            with open(live, encoding="utf-8") as handle:
                state = json.load(handle)
        except (OSError, ValueError):
            state = {}
        title = str(state.get("series_title") or state.get("title") or "legacy-series")
        slug = re.sub(r"[^a-z0-9]+", "-", slugify_ascii(title)).strip("-")[:60] or "legacy-series"
        stamp = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
        target_dir = os.path.join(memory_dir, "series", "legacy")
        os.makedirs(target_dir, exist_ok=True)
        archived = os.path.join(target_dir, f"{slug}-{stamp}.json")
        with open(archived, "w", encoding="utf-8") as handle:
            json.dump({"archived_reason": reason, "archived_at": stamp,
                       "identity": "legacy-parody-arc", "state": state},
                      handle, indent=2, ensure_ascii=False)
        os.remove(live)
    identity = {
        "studio": "true-crime",
        "studios_name": "Türkçe Gerçek Suç Stüdyosu",
        "language": "Turkish",
        "identity_changed_at": (now or datetime.datetime.now(datetime.timezone.utc)).isoformat(),
        "reason": reason,
        "legacy_arc_archive": archived,
        "legacy_engine": "disabled (LEGACY_PARODY_ENGINE_ENABLED must be true to run it)",
    }
    os.makedirs(memory_dir, exist_ok=True)
    with open(os.path.join(memory_dir, "identity.json"), "w", encoding="utf-8") as handle:
        json.dump(identity, handle, indent=2, ensure_ascii=False)
    return archived


def slugify_ascii(text: Any) -> str:
    table = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return str(text or "").translate(table).lower()


def archive_current(memory_dir: str, now: Optional[datetime.datetime] = None) -> Optional[str]:
    """Copy the current series state into memory/series/ and remove the live file.

    Returns the archive path, or None when there is nothing to archive.
    """
    live = os.path.join(memory_dir, "series_state.json")
    if not os.path.isfile(live):
        return None
    try:
        with open(live) as handle:
            state = json.load(handle)
    except (OSError, ValueError):
        return None
    title = str(state.get("series_title") or state.get("title") or "series")
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60] or "series"
    stamp = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    archive_dir = os.path.join(memory_dir, "series")
    os.makedirs(archive_dir, exist_ok=True)
    path = os.path.join(archive_dir, f"{slug}-{stamp}.json")
    with open(path, "w") as handle:
        json.dump(state, handle, indent=2, ensure_ascii=False)
    os.remove(live)
    return path
