"""
Turkish studio — series configuration.

Identity: TURKISH TRUE CRIME. The studio makes evidence-led Turkish
investigative episodes about real cases. Every episode starts from a case
dossier with traceable sources, and the editorial/legal gate runs before
anything is rendered.

The older parody story engine (`pipeline.py`, `brainrot/`) is kept for its
artifacts and history, but it is no longer this studio's identity and its
generator refuses to run. See `docs/true-crime-series-proposal.md`.
"""

# ---------------- identity ----------------
STUDIO_ID = "true-crime"
STUDIO_NAME = "Türkçe Gerçek Suç Stüdyosu"
# Everything a viewer reads or hears is Turkish. The only English fields are
# image prompts (the image model only understands English) and code.
LANGUAGE = "Turkish"

# ---------------- voice (edge-tts) ----------------
VOICE = "tr-TR-AhmetNeural"          # calm male documentary narrator
VOICE_FEMALE = "tr-TR-EmelNeural"
VOICE_RATE = "-6%"
VOICE_PITCH = "-1Hz"

# ---------------- episode shape ----------------
# A vertical short built from the case chronology. Long-form case episodes use
# the documentary format in the shared Phase 3 pipeline.
TARGET_SECONDS_MIN = 45
TARGET_SECONDS_MAX = 60
MIN_SCENES = 8
MAX_SCENES = 14

# ---------------- visual style ----------------
# Evidence-led documentary look. Never victims, minors or gore, and never
# images that could pass as real archival footage of the case.
STYLE_SUFFIX = ("restrained evidence-led true-crime documentary illustration: "
                "courthouse exteriors, maps, public documents and empty streets, "
                "muted palette, vertical 9:16 framing, no victims, no minors, "
                "no gore, no photorealistic reenactment, no fake archival footage")
IMAGE_NEGATIVE = ("victim, minor, child, blood, gore, corpse, weapon in use, "
                  "photorealistic reenactment, fake archival footage, text, watermark")

# ---------------- captions ----------------
CAPTIONS = True
CAPTION_MAX_CHARS = 42

# ---------------- rendering ----------------
WIDTH, HEIGHT = 1080, 1920
FPS = 30
KEN_BURNS = True
VIDEO_BITRATE = "900k"
AUDIO_BITRATE = "96k"

# ---------------- writing model chain (Groq primary) ----------------
GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
]
GROQ_MAX_COMPLETION_TOKENS = 12000
GEMINI_MODEL = "gemini-3.8-flash"

# ---------------- research ----------------
# Free, keyless sources for the first research pass. A live dossier still needs
# a court or official primary source; the editorial gate refuses without one.
WIKI_LANG = "tr"
WIKI_MAX_PAGES = 4
WIKI_EXTRACT_CHARS = 6000

# ---------------- paths ----------------
CASE_DIR = "research/dossiers"
CASE_SERIES_STATE = "memory/true_crime_series.json"
LEGACY_SERIES_STATE = "memory/series_state.json"
IDENTITY_PATH = "memory/identity.json"
ARCHIVE_DIR = "memory/series"

# ---------------- proposed series ----------------
# A proposal only. Nothing is scheduled, published or auto-started.
PROPOSED_SERIES = {
    "title": "Kanıt Zinciri",
    "subtitle": "Dosyası kapanmış davaların kronolojisi",
    "format": "vertical_short",
    "episodes_planned": 8,
    "rule": "Yalnızca mahkeme kararı ve resmî belgeyle doğrulanmış olgular anlatılır.",
}
