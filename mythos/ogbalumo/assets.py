import json, urllib.request, shutil
from pathlib import Path
from mythos import config as C

ROOT = C.VENDOR / "ogbalumo"
ROOT.mkdir(parents=True, exist_ok=True)

CHAR_SOURCES = {
    "soldier": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Soldier.glb",
    "xbot":    "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Xbot.glb",
    "robot":   "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/RobotExpressive/RobotExpressive.glb",
}

def _dl(url, dest, timeout=120, min_size=50000):
    if dest.exists() and dest.stat().st_size > min_size:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "MythosOgbalumo/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(dest)
        return dest.stat().st_size > min_size
    except Exception as e:
        print(f"DL_FAIL {url[:70]}: {e}")
        try: tmp.unlink()
        except: pass
        return False

def download_characters():
    out = {}
    for key, url in CHAR_SOURCES.items():
        dest = ROOT / f"{key}.glb"
        if _dl(url, dest):
            out[key] = str(dest)
            print(f"CHAR OK {key} -> {dest.name} ({dest.stat().st_size//1024}KB)")
    return out

def download_hdri():
    # Reuse existing Poly Haven catalog from assembly_engine if available, else fall back to a fixed rural night
    candidates = [
        ("https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/kloofendal_48d_partly_cloudy_puresky_1k.hdr",
         "sky_day.hdr"),
        ("https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/rogland_clear_night_1k.hdr",
         "sky_night.hdr"),
    ]
    for url, name in candidates:
        dest = ROOT / name
        if _dl(url, dest, min_size=50000):
            print(f"HDRI OK -> {dest.name}")
            return str(dest)
    return None

def fetch_episode_assets(episode):
    """Engine: download all needed episode assets; report manifest."""
    chars = download_characters()
    sky = download_hdri()
    manifest = {
        "episode_id": episode["id"],
        "characters": chars,
        "sky": sky,
        "procedural": ["village", "well", "chicken", "baobab_tree", "lanterns", "paths", "grass"],
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest
