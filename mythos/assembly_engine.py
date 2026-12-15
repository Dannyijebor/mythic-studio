import json, urllib.request, shutil, os
from pathlib import Path
from . import config as C
from .util import rng

ASSET_ROOT = C.VENDOR / "assets" / "assembly"
ASSET_ROOT.mkdir(parents=True, exist_ok=True)
POLY_API = "https://api.polyhaven.com"

# Real rigged humanoid FBX (three.js example asset, CC0/MIT) + GLB fallbacks
HUMANOID_FBX_URLS = [
    "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/fbx/Samba%20Dancing.fbx",
    "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/fbx/Samba Dancing.fbx",
]
HUMANOID_GLB_FALLBACKS = [
    "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Soldier.glb",
    "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/Xbot.glb",
    "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/CesiumMan/glTF-Binary/CesiumMan.glb",
]

MODEL_KEYWORDS_BY_SETTING = {
    "city": ["building", "house", "street_lamp", "street lamp", "car", "bench", "fence", "crate", "barrel", "tree"],
    "village": ["house", "wooden house", "street_lamp", "tree", "fence", "barrel", "crate", "rock"],
    "shrine": ["lantern", "statue", "tree", "rock", "torii", "fence"],
    "forest": ["tree", "pine", "rock", "boulder", "log", "statue"],
    "ruins": ["statue", "column", "pillar", "rock", "arch", "stone"],
    "castle": ["statue", "tower", "column", "arch", "fence", "rock", "lamp"],
    "citadel": ["statue", "column", "tower", "rock", "lamp"],
    "bell_tower": ["lantern", "statue", "tree", "rock", "stone"],
    "salt_marsh": ["rock", "tree", "reed", "wood"],
    "cliff": ["rock", "boulder", "tree", "stone"],
    "bridge": ["street_lamp", "lantern", "statue", "rock"],
}

def _get_json(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "MythosStudio/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

def _dl(url, dest: Path, timeout=120, min_size=1500):
    if dest.exists() and dest.stat().st_size > min_size:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "MythosStudio/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(dest)
        return dest.stat().st_size > min_size
    except Exception as e:
        print(f"DL_FAIL {url[:70]}... {e}")
        try: tmp.unlink()
        except: pass
        return False

def fetch_fbx_characters():
    """Download real rigged humanoid FBX (primary) and GLB fallback."""
    found = []
    for i, url in enumerate(HUMANOID_FBX_URLS):
        ext = ".fbx"
        dest = ASSET_ROOT / f"humanoid_fbx_{i}{ext}"
        if _dl(url, dest, timeout=150, min_size=100000):
            found.append({"name": f"FBX_Humanoid_{i}", "path": str(dest), "format": "fbx"})
            break
    if len(found) < 1:
        for i, url in enumerate(HUMANOID_GLB_FALLBACKS):
            dest = ASSET_ROOT / f"humanoid_glb_{i}.glb"
            if _dl(url, dest, timeout=120, min_size=50000):
                found.append({"name": f"GLB_Humanoid_{i}", "path": str(dest), "format": "glb"})
    # If only one downloaded, duplicate reference so protagonist + antagonist exist
    if len(found) == 1:
        found.append({**found[0], "name": found[0]["name"] + "_B"})
    return found

def _poly_catalog():
    try:
        return _get_json(f"{POLY_API}/assets?t=models", timeout=25)
    except Exception:
        return {}

def fetch_sky_hdri(tags, seed):
    r = rng(seed, "sky")
    cat = {}
    try:
        cat = _get_json(f"{POLY_API}/assets?t=hdris", timeout=25)
    except Exception:
        pass
    tags = [t.lower() for t in (tags or ["sky", "sunset", "night"])]
    matches = []
    for aid, info in cat.items():
        blob = " ".join([aid, info.get("name", "")] + info.get("categories", []) + info.get("tags", [])).lower()
        if any(t in blob for t in tags):
            matches.append(aid)
    candidates = sorted(matches) if matches else [
        "kloofendal_48d_partly_cloudy_puresky", "sunset_in_the_chalk_quarry",
        "the_sky_is_on_fire", "kloppenheim_06_puresky", "rogland_clear_night",
    ]
    r.shuffle(candidates)
    for aid in candidates[:6]:
        try:
            files = _get_json(f"{POLY_API}/files/{aid}", timeout=20)
            node = files.get("hdri", {})
            for res in ("2k", "1k"):
                for fmt in ("hdr", "exr", "jpg"):
                    entry = node.get(res, {}).get(fmt)
                    if isinstance(entry, dict) and entry.get("url"):
                        dest = ASSET_ROOT / f"sky_{aid}_{res}.{fmt}"
                        if _dl(entry["url"], dest, timeout=120, min_size=50000):
                            return {"id": aid, "path": str(dest)}
        except Exception:
            continue
    return None

def fetch_models_for_setting(keywords, seed, max_models=5):
    """Download real CC0 Poly Haven PBR models (gltf/fbx/blend) matching keywords."""
    r = rng(seed, "models", ",".join(keywords))
    cat = _poly_catalog()
    if not cat:
        return []
    picked = []
    seen = set()
    for kw in keywords:
        k = kw.lower()
        matches = []
        for aid, info in cat.items():
            blob = " ".join([aid, info.get("name", "")] + info.get("categories", []) + info.get("tags", [])).lower()
            if k in blob and not any(bad in blob for bad in ("character", "human", "food")):
                matches.append(aid)
        if not matches:
            continue
        r.shuffle(matches)
        for aid in matches[:2]:
            if aid in seen:
                continue
            sub = ASSET_ROOT / aid
            sub.mkdir(parents=True, exist_ok=True)
            saved = None
            try:
                files = _get_json(f"{POLY_API}/files/{aid}", timeout=20)
                for fmt in ("fbx", "gltf", "blend"):
                    node = files.get(fmt)
                    if not isinstance(node, dict):
                        continue
                    rn = node.get("1k") or node.get("2k") or next((v for v in node.values() if isinstance(v, dict)), None)
                    if not isinstance(rn, dict):
                        continue
                    for subk in (fmt, "fbx", "glb", "gltf", "blend"):
                        entry = rn.get(subk)
                        if isinstance(entry, dict) and entry.get("url"):
                            up = entry["url"].split("?")[0]
                            ext = "." + up.split(".")[-1] if "." in up else ".gltf"
                            dest = sub / f"{aid}{ext}"
                            if _dl(entry["url"], dest, timeout=120, min_size=2000):
                                for rel, inf in (entry.get("include") or {}).items():
                                    iu = inf.get("url") if isinstance(inf, dict) else inf
                                    if iu:
                                        _dl(iu, sub / str(rel).lstrip("/"), timeout=90, min_size=500)
                                saved = str(dest)
                                break
                    if saved:
                        break
                if saved:
                    seen.add(aid)
                    picked.append({"id": aid, "keyword": kw, "path": saved})
                    break
            except Exception:
                continue
        if len(picked) >= max_models:
            break
    return picked

def assemble_world_assets(story, world, seed):
    """Engine 32: download FBX characters, real HDRI sky, real PBR buildings/props."""
    setting = story.get("setting", {})
    env_types = [l.get("type", "") for l in world.get("locations", [])] or ["city"]
    keywords = []
    for et in env_types:
        keywords += MODEL_KEYWORDS_BY_SETTING.get(et, ["tree", "rock", "house", "lamp"])
    # city always gets buildings/lamps/cars
    if any(et in ("village", "citadel", "castle", "bridge") for et in env_types):
        keywords += ["building", "house", "street_lamp", "car"]
    # Deduplicate preserving order
    kws = list(dict.fromkeys(keywords))

    chars = fetch_fbx_characters()
    sky = fetch_sky_hdri(setting.get("hdri", ["sky", "sunset"]), seed)
    models = fetch_models_for_setting(kws, seed, max_models=5)

    manifest = {
        "characters": chars,
        "sky": sky,
        "models": models,
        "keywords": kws,
        "generated_at_seed": seed,
    }
    p = ASSET_ROOT / "assembly_manifest.json"
    p.write_text(json.dumps(manifest, indent=2))
    return manifest
