import urllib.request, shutil
from pathlib import Path
from . import config as C

HUM_DIR = C.VENDOR / "assets" / "humanoids"
HUM_DIR.mkdir(parents=True, exist_ok=True)

CC0_HUMANOIDS = {
    "xbot": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Xbot.glb",
    "soldier": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Soldier.glb",
    "cesium_man": "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/CesiumMan/glTF-Binary/CesiumMan.glb",
    "robot_expressive": "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/RobotExpressive/RobotExpressive.glb",
}

def _dl(url, dest, timeout=45):
    if dest.exists() and dest.stat().st_size > 2000:
        return True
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

def fetch_humanoid_pack():
    """Download cached CC0 rigged GLB/FBX humanoid references. Returns manifest dict."""
    found = {}
    for key, url in CC0_HUMANOIDS.items():
        ext = ".fbx" if url.lower().endswith(".fbx") else ".glb"
        dest = HUM_DIR / f"{key}{ext}"
        if _dl(url, dest):
            found[key] = str(dest)
    return found

def sanitize_background_models(models):
    """Engine 34 helper: keep CC0 models safe for background ring only."""
    safe = []
    for m in (models or [])[:2]:
        if not isinstance(m, dict):
            continue
        kind = (m.get("kind") or "rock").lower()
        if kind in ("tree", "statue", "rock", "lantern", "boulder"):
            safe.append({"path": m.get("path"), "kind": kind, "background": True})
    return safe
