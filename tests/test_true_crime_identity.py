"""Identity, research and memory tests for the Turkish True Crime studio."""
from __future__ import annotations

import datetime
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import case_research  # noqa: E402
import config  # noqa: E402
import identity  # noqa: E402
import series_memory  # noqa: E402

TURKISH_SCENES = {
    "title": "Kanıt Zinciri",
    "scenes": [
        {"narration": "Dosya 1998 yılında açıldı ve mahkeme kaydı bu tarihi doğruluyor.",
         "status": "conviction", "source_ids": ["src1", "src2"]},
        {"narration": "Tanık ifadesi sonraki duruşmada okundu, karar metni bunu gösteriyor.",
         "status": "conviction", "source_ids": ["src1", "src2"]},
    ],
}
ENGLISH_SCENES = {
    "title": "Chain of Evidence",
    "scenes": [
        {"narration": "The case was opened in 1998 and the court record confirms that date.",
         "status": "conviction", "source_ids": ["src1", "src2"]},
    ],
}


def full_dossier() -> dict:
    return {
        "case_title": "Örnek dava",
        "jurisdiction": "İstanbul",
        "case_status": "conviction",
        "as_of_date": "2026-01-15",
        "timeline": [
            {"date": "1998-04-02", "event": "Dava açıldı.", "source_ids": ["src1"]},
            {"date": "2001-06-11", "event": "Mahkeme kararı açıklandı.", "source_ids": ["src2"]},
        ],
        "sources": [
            {"id": "src1", "url": "https://kararlar.example.gov.tr/1",
             "publisher": "Yargıtay", "type": "court_record"},
            {"id": "src2", "url": "https://haber.example.com/2",
             "publisher": "Örnek Gazete", "type": "reputable_journalism"},
        ],
        "allegations": [
            {"text": "İddia mahkeme kararıyla sabit görüldü.", "status": "conviction",
             "source_ids": ["src1", "src2"]},
        ],
        "victims_protected": True,
        "minors_protected": True,
        "sensational": False,
        "synthetic": False,
    }


def fake_wiki(url: str) -> dict:
    if "list=search" in url:
        return {"query": {"search": [{"title": "Örnek dava", "snippet": "dava"}]}}
    extract = ("Dava 1998 yılında açıldı ve kamuoyuna duyuruldu. "
               "Mahkeme 2001 yılında kararını açıkladı ve gerekçe yayımlandı. "
               + "Metin. " * 90)
    return {"query": {"pages": {"1": {"extract": extract}}}}


class IdentityTests(unittest.TestCase):
    def test_studio_is_turkish_true_crime(self):
        self.assertEqual(config.STUDIO_ID, "true-crime")
        self.assertEqual(config.LANGUAGE, "Turkish")
        self.assertEqual(config.VOICE, "tr-TR-AhmetNeural")
        self.assertIn("true-crime", config.STYLE_SUFFIX)
        self.assertEqual(config.PROPOSED_SERIES["title"], "Kanıt Zinciri")

    def test_turkish_text_passes_language_check(self):
        self.assertEqual(identity.language_errors(TURKISH_SCENES["scenes"][0]["narration"]), [])

    def test_english_text_fails_language_check(self):
        problems = identity.language_errors(ENGLISH_SCENES["scenes"][0]["narration"])
        self.assertTrue(problems)

    def test_script_gate_separates_the_two_languages(self):
        self.assertEqual(identity.script_errors(TURKISH_SCENES), [])
        self.assertTrue(identity.script_errors(ENGLISH_SCENES))

    def test_other_studio_id_is_refused(self):
        with self.assertRaises(ValueError):
            identity.assert_studio("trendscope")

    def test_legacy_engine_is_off_by_default(self):
        self.assertFalse(identity.legacy_engine_allowed({}))
        self.assertTrue(identity.legacy_engine_allowed({"LEGACY_PARODY_ENGINE_ENABLED": "true"}))

    def test_legacy_generator_refuses_to_run(self):
        import subprocess

        result = subprocess.run(
            [sys.executable, "pipeline.py", "write", "--episode", "EP-TEST"],
            cwd=str(ROOT), capture_output=True, text=True,
            env={**os.environ, "LEGACY_PARODY_ENGINE_ENABLED": ""},
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("disabled", result.stdout + result.stderr)
        self.assertFalse((ROOT / "episodes" / "EP-TEST" / "script.json").exists())


class DossierGateTests(unittest.TestCase):
    def test_checked_dossier_passes_the_gate(self):
        self.assertEqual(case_research.check_dossier(full_dossier()), [])

    def test_draft_is_refused(self):
        draft = full_dossier()
        draft["draft"] = True
        draft["jurisdiction"] = ""
        draft["case_status"] = "unknown"
        draft["allegations"] = []
        draft["sources"] = [draft["sources"][0]]
        problems = case_research.check_dossier(draft)
        self.assertTrue(any("draft" in p for p in problems))
        self.assertTrue(any("source" in p for p in problems))

    def test_single_domain_is_refused_even_with_two_urls(self):
        dossier = full_dossier()
        dossier["sources"][1]["url"] = "https://kararlar.example.gov.tr/2"
        dossier["sources"][1]["publisher"] = "Yargıtay"
        self.assertTrue(any("domain" in p for p in case_research.check_dossier(dossier)))

    def test_research_draft_from_offline_sources_is_incomplete(self):
        draft = case_research.build_draft("Örnek dava", fetcher=fake_wiki)
        self.assertTrue(draft["draft"])
        self.assertGreaterEqual(len(draft["sources"]), 1)
        self.assertTrue(draft["timeline"])
        self.assertEqual(draft["case_status"], "unknown")
        self.assertEqual(draft["allegations"], [])
        self.assertIn("primary" , " ".join(draft["operator_actions"]))
        problems = case_research.check_dossier(draft)
        self.assertTrue(problems)


class SeriesMemoryTests(unittest.TestCase):
    def test_record_case_appends_and_keeps_legal_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            series_memory.record_case(tmp, case_title="Örnek dava", episode_number=1,
                                      legal_status="allegation", source_ids=["src1", "src2"])
            state = series_memory.record_case(tmp, case_title="İkinci dava", episode_number=2,
                                              legal_status="conviction", source_ids=["src3"])
            self.assertEqual(state["episodes"], 2)
            self.assertEqual(state["cases"][0]["legal_status"], "allegation")
            self.assertEqual(state["cases"][1]["legal_status"], "conviction")
            self.assertEqual(state["studio"], "true-crime")
            saved = json.loads(Path(tmp, "true_crime_series.json").read_text())
            self.assertEqual(len(saved["cases"]), 2)

    def test_record_case_needs_a_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                series_memory.record_case(tmp, case_title="", episode_number=1,
                                          legal_status="unknown", source_ids=[])

    def test_legacy_arc_is_archived_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            live = Path(tmp, "series_state.json")
            live.write_text(json.dumps({"title": "Kereste Kıyısı 3. Bölüm",
                                        "episode_number": 3, "character": "x"}))
            archived = series_memory.archive_legacy_arc(tmp, "identity correction")
            self.assertFalse(live.exists())
            self.assertTrue(archived and os.path.isfile(archived))
            payload = json.loads(Path(archived).read_text())
            self.assertEqual(payload["state"]["episode_number"], 3)
            self.assertEqual(payload["identity"], "legacy-parody-arc")
            marker = json.loads(Path(tmp, "identity.json").read_text())
            self.assertEqual(marker["studio"], "true-crime")
            self.assertEqual(marker["legacy_arc_archive"], archived)

    def test_archive_without_state_is_a_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(series_memory.archive_legacy_arc(tmp, "nothing to move"))


if __name__ == "__main__":
    unittest.main()
