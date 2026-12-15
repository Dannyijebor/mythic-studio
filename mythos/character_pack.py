import json, urllib.request, shutil, zipfile
from pathlib import Path
from . import config as C

PACK_DIR = C.VENDOR / "assets" / "characters"
PACK_DIR.mkdir(parents=True, exist_ok=True)

# three.js characters have embedded animation clips ("Idle", "Walk", "Run", "Punch", "Wave", ...)
THREEJS_FALLBACK = {
    "Soldier": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Soldier.glb",
    "RobotExpressive": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/RobotExpressive/RobotExpressive.glb",
    "Xbot": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Xbot.glb",
}

KAYKIT_ZIP_URLS = [
    "https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/archive/refs/heads/main.zip",
    "https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/archive/refs/heads/master.zip",
]
PREFERRED_CHARS = ["knight", "barbarian", "mage", "rogue", "ranger"]

def _dl(url, dest: Path, timeout=120):
    if dest.exists() and dest.stat().st_size > 2000:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "MythosStudio/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(dest)
        return dest.stat().st_size > 2000
    except Exception:
        try: tmp.unlink()
        except: pass
        return False

def _scan_kaykit(root: Path):
    all_files = sorted(list(root.rglob("*.glb")) + list(root.rglob("*.gltf")))
    if not all_files:
        return None
    by_stem = {}
    for f in all_files:
        if f.suffix.lower() == ".glb":
            by_stem[f.stem.lower()] = f
    for f in all_files:
        if f.suffix.lower() != ".glb" and f.stem.lower() not in by_stem:
            by_stem[f.stem.lower()] = f

    chars = []
    used = set()
    for want in PREFERRED_CHARS:
        for stem, f in by_stem.items():
            low_path = str(f).lower()
            if want in stem and "anim" not in low_path and "scene" not in stem:
                if f not in used:
                    chars.append({"name": f.stem, "path": str(f)})
                    used.add(f)
                break

    anim_list = []
    seen = set()
    for f in all_files:
        if f in used: continue
        stem = f.stem.lower()
        low_path = str(f).lower()
        if "scene" in stem: continue
        # everything else in the zip is a candidate animation file
        key = stem
        if key in seen:
            continue
        seen.add(key)
        anim_list.append(str(f))

    return {"source": "kaykit", "characters": chars, "animations_files": anim_list}

def _try_kaykit():
    extract_dir = PACK_DIR / "kaykit"
    if extract_dir.exists() and any(extract_dir.rglob("*.glb")):
        return _scan_kaykit(extract_dir)
    zip_path = PACK_DIR / "kaykit_adventurers.zip"
    for url in KAYKIT_ZIP_URLS:
        if _dl(url, zip_path, timeout=120):
            try:
                with zipfile.ZipFile(zip_path) as z:
                    z.extractall(extract_dir)
                return _scan_kaykit(extract_dir)
            except Exception as e:
                print("KayKit unzip warn:", e)
    return None

def _try_threejs():
    out = []
    for name, url in THREEJS_FALLBACK.items():
        dest = PACK_DIR / f"threejs_{name}.glb"
        if _dl(url, dest, timeout=90):
            out.append({"name": name, "path": str(dest)})
    if not out:
        return None
    return {"source": "threejs", "characters": out, "animations_files": []}

def fetch_character_pack():
    cached = PACK_DIR / "manifest.json"
    if cached.exists():
        try:
            m = json.loads(cached.read_text())
            src = m.get("source", "")
            chars = m.get("characters", [])
            anims = m.get("animations_files", []) or []
            chars_ok = len(chars) >= 2 and all(Path(c["path"]).exists() for c in chars)
            anims_ok = all(Path(p).exists() for p in anims)
            if src == "threejs" and chars_ok:
                return m
            if src == "kaykit" and chars_ok and anims_ok and len(anims) >= 1:
                return m
            # otherwise keep falling through to re-download / re-scan
        except Exception:
            pass

    kay = None
    try:
        kay = _try_kaykit()
    except Exception as e:
        print("KayKit failed:", e)
    kay_chars = len((kay or {}).get("characters", []))
    kay_anims = len((kay or {}).get("animations_files", []))
    if kay and kay_chars >= 2 and kay_anims >= 1:
        manifest = kay
        print(f"Character pack: KayKit usable (chars={kay_chars} anims={kay_anims})")
    else:
        print(f"KayKit unusable (chars={kay_chars} anims={kay_anims}), using three.js embedded-animation pack")
        manifest = _try_threejs()
        if not manifest:
            raise RuntimeError("No CC0 character pack with animations available")
    cached.write_text(json.dumps(manifest, indent=2))
    return manifest
