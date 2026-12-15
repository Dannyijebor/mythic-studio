import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORAGE = Path(os.environ.get("MYTHOS_STORAGE", str(ROOT / "storage"))).resolve()
JOBS = STORAGE / "jobs"
BLENDS = STORAGE / "blends"
RENDERS = STORAGE / "renders"
AUDIO = STORAGE / "audio"
VOICE = AUDIO / "voice"
MUSIC = AUDIO / "music"
SFX = AUDIO / "sfx"
MIX = AUDIO / "mix"
SUBS = STORAGE / "subs"
CLIPS = STORAGE / "clips"
EXPORT = STORAGE / "export"
VENDOR = ROOT / "vendor"
PIPER_VOICES = VENDOR / "piper_voices"

for d in (JOBS, BLENDS, RENDERS, AUDIO, VOICE, MUSIC, SFX, MIX, SUBS, CLIPS, EXPORT, VENDOR, PIPER_VOICES):
    d.mkdir(parents=True, exist_ok=True)

FPS = int(os.environ.get("MYTHOS_FPS", "24"))
RENDER_SAMPLES = int(os.environ.get("MYTHOS_RENDER_SAMPLES", "12"))
RENDER_W, RENDER_H = (int(x) for x in os.environ.get("MYTHOS_RENDER_RES", "640x360").split("x"))
SCENE_FRAMES = int(os.environ.get("MYTHOS_SCENE_FRAMES", "48"))
QC_THRESHOLD = float(os.environ.get("MYTHOS_QC_THRESHOLD", "70"))
