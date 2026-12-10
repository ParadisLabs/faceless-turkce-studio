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
