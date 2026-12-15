import json, urllib.request, shutil, zipfile
from pathlib import Path
from . import config as C

PACK_DIR = C.VENDOR / "assets" / "characters"
PACK_DIR.mkdir(parents=True, exist_ok=True)

THREEJS_FALLBACK = {
    "Xbot": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Xbot.glb",
    "Soldier": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Soldier.glb",
    "RobotExpressive": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/RobotExpressive/RobotExpressive.glb",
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
    # Prefer .glb over .gltf when both exist for same stem
    by_stem = {}
    for f in all_files:
        if f.suffix.lower() == ".glb":
            by_stem[f.stem.lower()] = f
    for f in all_files:
        if f.suffix.lower() != ".glb" and f.stem.lower() not in by_stem:
            by_stem[f.stem.lower()] = f

    # Characters: match preferred names, exclude animation/rig paths
    chars = []
    used = set()
    for want in PREFERRED_CHARS:
        for stem, f in by_stem.items():
            low_path = str(f).lower()
            if want in stem and "anim" not in low_path and "rig_" not in stem and "scene" not in stem:
                if f not in used:
                    chars.append({"name": f.stem, "path": str(f)})
                    used.add(f)
                break

    # Animations: files in Animations/ path or names like Rig_Medium_*, Rig_Large_*
    anim_files = []
    for f in all_files:
        if f in used:
            continue
        low_path = str(f).lower()
        stem = f.stem.lower()
        if ("/animations/" in low_path or "\\animations\\" in low_path
                or "rig_medium" in stem or "rig_large" in stem
                or stem.startswith("rig_")
                or "movementbasic" in stem or "movementadvanced" in stem
                or "combatmelee" in stem or "combatranged" in stem
                or "general" in stem or "simulation" in stem):
            # Prefer .glb and skip duplicates by stem
            if f.suffix.lower() == ".glb" or stem not in [a.stem.lower() for a in anim_files]:
                anim_files.append(f)
    # Deduplicate animations by stem preferring glb
    dedup = {}
    for f in anim_files:
        k = f.stem.lower()
        if k not in dedup or (f.suffix.lower() == ".glb" and dedup[k].suffix.lower() != ".glb"):
            dedup[k] = f
    anim_list = [str(f) for f in dedup.values()]

    if len(chars) < 2:
        # fallback: take first character-like glbs in Characters folder
        for f in all_files:
            if f in used: continue
            if "character" in str(f).lower() and "anim" not in str(f).lower():
                chars.append({"name": f.stem, "path": str(f)})
                used.add(f)
                if len(chars) >= 4: break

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
            ok = all(Path(c["path"]).exists() for c in m.get("characters", []))
            anim_ok = all(Path(p).exists() for p in m.get("animations_files", []))
            if ok and anim_ok and len(m.get("characters", [])) >= 2:
                return m
        except Exception:
            pass
    kay = None
    try:
        kay = _try_kaykit()
    except Exception as e:
        print("KayKit failed:", e)
    if kay and len(kay["characters"]) >= 2:
        manifest = kay
    else:
        manifest = _try_threejs()
        if not manifest:
            raise RuntimeError("No CC0 character pack available")
    cached.write_text(json.dumps(manifest, indent=2))
    return manifest
