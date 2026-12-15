import json, urllib.request, shutil, zipfile, io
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

PREFERRED = ["Knight", "Barbarian", "Mage", "Rogue", "Ranger", "Mage"]

def _dl(url, dest: Path, timeout=90):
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

def _scan_kaykit(root: Path):
    glbs = sorted(root.rglob("*.glb"))
    gltfs = sorted(root.rglob("*.gltf"))
    # Prefer .glb (self-contained). KayKit usually includes both.
    files = glbs if glbs else gltfs
    if not files:
        return None
    by_name = {f.stem.lower(): f for f in files}
    picked = []
    for want in PREFERRED:
        for k, f in by_name.items():
            if want.lower() in k and "anim" not in k and "scene" not in k:
                if f not in picked:
                    picked.append(f)
                break
    # Also detect separate animation file if it exists
    anim_file = None
    for f in files:
        if "anim" in f.stem.lower():
            anim_file = f
            break
    if len(picked) < 2:
        for f in files[:4]:
            if f not in picked:
                picked.append(f)
    return {
        "source": "kaykit",
        "characters": [{"name": f.stem, "path": str(f)} for f in picked],
        "animations_file": str(anim_file) if anim_file else None,
    }

def _try_threejs():
    out = []
    for name, url in THREEJS_FALLBACK.items():
        dest = PACK_DIR / f"threejs_{name}.glb"
        if _dl(url, dest, timeout=90):
            out.append({"name": name, "path": str(dest)})
    if not out:
        return None
    return {"source": "threejs", "characters": out, "animations_file": None}

def fetch_character_pack():
    """Download and cache a CC0 rigged character pack with embedded animations."""
    cached_manifest = PACK_DIR / "manifest.json"
    if cached_manifest.exists():
        try:
            m = json.loads(cached_manifest.read_text())
            # verify files still exist
            ok = all(Path(c["path"]).exists() for c in m.get("characters", []))
            if ok and len(m.get("characters", [])) >= 2:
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
            raise RuntimeError("No CC0 character pack could be downloaded")
    cached_manifest.write_text(json.dumps(manifest, indent=2))
    return manifest
