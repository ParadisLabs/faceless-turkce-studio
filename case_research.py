#!/usr/bin/env python3
"""Case research for the Turkish True Crime studio.

This is the first, free research pass: it searches Turkish Wikipedia (keyless,
publicly licensed) for a case and writes a **draft dossier** to
``research/dossiers/<slug>.json``.

It never states a fact it did not read, never invents an allegation, and never
marks a case as solved. A draft is not a dossier: the editorial gate refuses a
dossier that has no court/official primary source, no jurisdiction, no case
status and no two independent sources. The operator supplies those from real
records (court decision, prosecutor's statement, official gazette) before any
live production can run.

    python case_research.py "örnek dava başlığı"
    python case_research.py --check research/dossiers/<slug>.json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

import config

UA = {"User-Agent": "TurkishTrueCrimeStudio/1.0 (evidence-led research)"}
WIKI_API = "https://{lang}.wikipedia.org/w/api.php"
YEAR_RE = re.compile(r"\b(1[5-9]\d\d|20\d\d)\b")


def slugify(value: str) -> str:
    text = str(value or "dava").lower()
    table = str.maketrans("çğıöşü", "cgiosu")
    text = text.translate(table)
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:70] or "dava"


def _get_json(params: Dict[str, str], tries: int = 3, fetcher=None) -> Dict[str, Any]:
    query = urllib.parse.urlencode({**params, "format": "json"})
    url = WIKI_API.format(lang=config.WIKI_LANG) + "?" + query
    if fetcher is not None:
        return fetcher(url)
    last = None
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001 - retried, then reported
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"case research: request failed: {url} -> {last}")


def search_pages(case_title: str, limit: int = 6, fetcher=None) -> List[Dict[str, str]]:
    data = _get_json({
        "action": "query", "list": "search", "srsearch": case_title,
        "srlimit": str(limit),
    }, fetcher=fetcher)
    hits = []
    for item in (data.get("query", {}).get("search") or []):
        title = str(item.get("title") or "").strip()
        if title:
            hits.append({"title": title,
                         "hint": re.sub(r"<[^>]+>", "", item.get("snippet") or "")})
    return hits


def page_extract(title: str, fetcher=None) -> str:
    data = _get_json({
        "action": "query", "prop": "extracts", "explaintext": "1",
        "titles": title, "redirects": "1",
    }, fetcher=fetcher)
    for page in (data.get("query", {}).get("pages") or {}).values():
        return str(page.get("extract") or "")
    return ""


def clean(text: str) -> str:
    text = re.sub(r"\n=+\s*.+?\s*=+\n", "\n\n", str(text or ""))
    text = re.sub(r"\[\d+\]", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def timeline_from(source_id: str, text: str, limit: int = 8) -> List[Dict[str, str]]:
    """Pull dated sentences out of one source. Nothing is inferred."""
    events: List[Dict[str, str]] = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        match = YEAR_RE.search(sentence)
        if not match:
            continue
        body = sentence.strip()
        if len(body) < 30:
            continue
        events.append({"date": match.group(1), "event": body[:400],
                       "source_ids": [source_id]})
        if len(events) >= limit:
            break
    return events


def build_draft(case_title: str, fetcher=None, now: Optional[datetime] = None) -> Dict[str, Any]:
    """Build a source-linked but deliberately incomplete dossier draft."""
    title = str(case_title or "").strip()
    if not title:
        raise ValueError("a case title or search phrase is required")
    hits = search_pages(title, fetcher=fetcher)
    if not hits:
        raise RuntimeError(f"case research: no Turkish Wikipedia page for '{title}'")
    sources: List[Dict[str, Any]] = []
    timeline: List[Dict[str, str]] = []
    for number, hit in enumerate(hits[: config.WIKI_MAX_PAGES], start=1):
        try:
            text = clean(page_extract(hit["title"], fetcher=fetcher))
        except Exception as exc:  # noqa: BLE001 - one page failure is not fatal
            print(f"[research] {hit['title']}: {exc}", file=sys.stderr)
            continue
        if len(text) < 400:
            continue
        source_id = f"src{number}"
        sources.append({
            "id": source_id,
            "title": hit["title"],
            "url": "https://{}.wikipedia.org/wiki/{}".format(
                config.WIKI_LANG, urllib.parse.quote(hit["title"].replace(" ", "_"))),
            "publisher": "Vikipedi (tr.wikipedia.org)",
            "type": "reputable_reference",
        })
        timeline.extend(timeline_from(source_id, text))
        time.sleep(0.5)
    if not sources:
        raise RuntimeError(f"case research: every page for '{title}' was unusable")
    stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    draft = {
        "case_title": title,
        "jurisdiction": "",
        "case_status": "unknown",
        "as_of_date": stamp.date().isoformat(),
        "timeline": timeline,
        "sources": sources,
        "allegations": [],
        "victims_protected": True,
        "minors_protected": True,
        "sensational": False,
        "synthetic": False,
        "draft": True,
        "research_note": (
            "Bu dosya yalnızca ücretsiz Vikipedi metinlerinden derlenmiş bir "
            "araştırma taslağıdır. İddialar, mahkeme kayıtları ve resmî belgeler "
            "operatör tarafından eklenmeden yayına veya üretime alınamaz."
        ),
        "generated_at": stamp.isoformat(),
        "operator_actions": [
            "Add the court decision or official prosecutor statement as a primary source.",
            "Set jurisdiction and the current case_status from that record.",
            "Add at least one allegation with its legal status and two independent sources.",
            "Confirm the timeline date by date against the primary record.",
            "Remove the 'draft' flag only after the gate passes.",
        ],
    }
    return draft


def check_dossier(dossier: Dict[str, Any]) -> List[str]:
    """Gate a dossier with the shared editorial rules plus the draft rule."""
    from shared.production.editorial import validate_dossier

    problems = validate_dossier(config.STUDIO_ID, dossier)
    if dossier.get("draft") is True:
        problems.append("dossier is still a research draft; a live episode needs a checked dossier")
    domains = set()
    for source in dossier.get("sources") or []:
        host = str((source or {}).get("url") or "").split("/")
        if len(host) > 2:
            domains.add(host[2].lower())
    if len(domains) < 2:
        problems.append("sources come from one domain only; add an independent publisher")
    return problems


def dossier_path(case_title: str) -> str:
    return os.path.join(config.CASE_DIR, f"{slugify(case_title)}.json")


def save_draft(dossier: Dict[str, Any], path: Optional[str] = None) -> str:
    target = path or dossier_path(dossier["case_title"])
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    if os.path.exists(target):
        raise FileExistsError(f"{target} already exists; edit it instead of overwriting research")
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(dossier, handle, indent=2, ensure_ascii=False)
    return target


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="Turkish true-crime case research (draft dossiers).")
    parser.add_argument("case_title", nargs="?", default="")
    parser.add_argument("--out", default="", help="explicit draft path")
    parser.add_argument("--check", default="", help="validate an existing dossier file")
    args = parser.parse_args(argv)

    if args.check:
        with open(args.check, encoding="utf-8") as handle:
            dossier = json.load(handle)
        problems = check_dossier(dossier)
        print(json.dumps({"path": args.check, "ok": not problems, "problems": problems},
                         indent=2, ensure_ascii=False))
        return 0 if not problems else 1

    if not args.case_title:
        parser.error("a case title is required (or use --check)")
    draft = build_draft(args.case_title)
    path = save_draft(draft, args.out or None)
    print(json.dumps({"draft": path, "sources": len(draft["sources"]),
                      "timeline_events": len(draft["timeline"]),
                      "gate": check_dossier(draft)}, indent=2, ensure_ascii=False))
    print("[research] draft written. Add primary records before live production.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
