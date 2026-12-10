# Turkish studio — True Crime series proposal

**Status: proposal only.** Nothing here is scheduled, published or started.
The owner approves it before the first live case is produced.

## Identity decision

The Turkish studio is **TURKISH TRUE CRIME**. This is not a new preference; it
is the direction that was already established for `faceless-turkce-studio`, and
it is the identity the shared Phase 3 contract already carries
(`STUDIO_ALIASES["turkce"] = "true-crime"`, `LANGUAGES["true-crime"] = "tr"`,
`OPSHUB_STUDIO: true-crime` in the workflows).

The earlier material does not match that identity:

| Material | Where it lives now | Status |
|---|---|---|
| "Kereste Kıyısı" story arc (3 episodes) | `memory/series/legacy/kereste-kiyisi-3-bolum-*.json` | archived, never continued |
| Brainrot Türkçe episodes EP-001…EP-007 | `artifacts/brainrot/EP-*/` | preserved, not deleted |
| Parody story engine | `pipeline.py`, `brainrot/` | kept, generator disabled |
| Turkish historical-drama scripts in Deep History | other repo | not this studio's output |

Nothing was deleted. The old arc state was copied into `memory/series/legacy/`
and removed from the live slot, so no future run continues it by accident.

## Proposed series: "Kanıt Zinciri"

* **Working title:** Kanıt Zinciri
* **Subtitle:** Dosyası kapanmış davaların kronolojisi
* **Language:** Turkish (narration, titles, captions, subtitles)
* **Format:** vertical 9:16 short, 45–60 s per episode, one case per episode
* **Planned length:** 8 episodes, then the series closes and a new one starts
* **Narrator voice:** `tr-TR-AhmetNeural`, calm documentary read
* **Visual direction:** evidence-led documentary illustration — courthouse
  exteriors, maps, public documents, empty streets. No victims, no minors, no
  gore, no reenactment that could pass as real footage of the case.

### Editorial rule

An episode exists only if a **checked case dossier** exists. The dossier needs:

1. at least two independent sources from two different publishers;
2. at least one court or official primary source (court decision, prosecutor
   statement, official gazette);
3. a stated jurisdiction and current legal status (`allegation`, `investigation`,
   `charged`, `trial`, `convicted`, `acquitted`, `appeal`, `overturned`,
   `unresolved`);
4. at least one allegation, each with its legal status and two source references;
5. a dated, sourced timeline; the narration follows that order;
6. victim and minor protection confirmed, sensational framing rejected.

The gate runs twice: once on the dossier and once on the script (every scene
keeps its source ids and legal status). A blocked run renders nothing.

### Research path

`case_research.py` does the free first pass:

```bash
python case_research.py "dava başlığı"        # writes research/dossiers/<slug>.json (draft)
python case_research.py --check research/dossiers/<slug>.json
```

The draft is deliberately incomplete: Wikipedia is a lead, not evidence. The
gate refuses a draft. The operator adds the primary record by hand, then the
dossier can go to live production.

### Production path

```bash
python phase3_produce.py --mode live \
  --topic "<case title>" \
  --research-dossier research/dossiers/<slug>.json \
  --out artifacts/production --json
```

or from OpsHub (Studio launchpad → True Crime · Turkish), which sends a
repository dispatch that `phase3-production.yml` handles. Live runs require
`PHASE3_LIVE_PRODUCTION_ENABLED=true`; nothing publishes.

### Episode 1 candidate (owner to confirm)

The first case must be one with a **published court decision** and no living
minor involved, so the primary source exists and the protection rules hold.
The owner picks the case; this proposal does not name one.
