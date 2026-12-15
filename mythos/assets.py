import json, urllib.request, os, shutil
from pathlib import Path
from . import config as C
from .util import rng

ASSET_DIR = C.VENDOR / "assets" / "polyhaven"
ASSET_DIR.mkdir(parents=True, exist_ok=True)
API = "https://api.polyhaven.com"

FALLBACK_HDRIS = [
    "rogland_clear_night", "satara_night", "moonless_golf", "dikhololo_night",
    "kloofendal_48d_partly_cloudy_puresky", "sunset_in_the_chalk_quarry",
    "the_sky_is_on_fire", "forest_slope", "kloppenheim_06_puresky",
]

def _get_json(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "MythosAnimeStudio/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

def _download(url, dest: Path, timeout=60):
    if dest.exists() and dest.stat().st_size > 1000:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "MythosAnimeStudio/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp, "wb") as f:
            shutil.copyfileobj(resp, f)
        tmp.replace(dest)
        return dest.exists() and dest.stat().st_size > 1000
    except Exception:
        try: tmp.unlink()
        except Exception: pass
        return False

_HDRI_LIST = None
_MODEL_LIST = None

def _hdri_catalog():
    global _HDRI_LIST
    if _HDRI_LIST is not None:
        return _HDRI_LIST
    try:
        data = _get_json(f"{API}/assets?t=hdris", timeout=25)
        _HDRI_LIST = data
    except Exception:
        _HDRI_LIST = {}
    return _HDRI_LIST

def _model_catalog():
    global _MODEL_LIST
    if _MODEL_LIST is not None:
        return _MODEL_LIST
    try:
        data = _get_json(f"{API}/assets?t=models", timeout=25)
        _MODEL_LIST = data
    except Exception:
        _MODEL_LIST = {}
    return _MODEL_LIST

def _pick_hdri(tags, r):
    cat = _hdri_catalog()
    tags = [t.lower() for t in tags]
    matches = []
    for aid, info in cat.items():
        blob = " ".join([aid, info.get("name", "")] + info.get("categories", []) + info.get("tags", [])).lower()
        if any(t in blob for t in tags):
            matches.append(aid)
    if matches:
        aid = r.choice(sorted(matches))
    else:
        aid = r.choice(FALLBACK_HDRIS)
    try:
        files = _get_json(f"{API}/files/{aid}", timeout=25)
        node = files.get("hdri", {})
        for res in ("1k", "2k"):
            rn = node.get(res, {})
            for fmt in ("hdr", "exr"):
                entry = rn.get(fmt)
                if isinstance(entry, dict) and entry.get("url"):
                    dest = ASSET_DIR / f"{aid}_{res}.{fmt}"
                    if _download(entry["url"], dest, timeout=90):
                        return str(dest)
    except Exception:
        pass
    # fallback fixed download
    for aid2 in FALLBACK_HDRIS:
        try:
            files = _get_json(f"{API}/files/{aid2}", timeout=20)
            entry = files.get("hdri", {}).get("1k", {}).get("hdr")
            if entry and entry.get("url"):
                dest = ASSET_DIR / f"{aid2}_1k.hdr"
                if _download(entry["url"], dest, timeout=90):
                    return str(dest)
        except Exception:
            continue
    return None

def _download_model_entry(aid, entry, asset_subdir: Path):
    main_url = entry.get("url")
    if not main_url:
        return None
    url_path = main_url.split("?")[0]
    ext = ".glb" if url_path.endswith(".glb") else (".gltf" if url_path.endswith(".gltf") else (".fbx" if url_path.endswith(".fbx") else (".blend" if url_path.endswith(".blend") else ".bin")))
    main_dest = asset_subdir / f"{aid}{ext}"
    if not _download(main_url, main_dest, timeout=120):
        return None
    includes = entry.get("include") or {}
    if isinstance(includes, dict):
        for rel, info in includes.items():
            inc_url = info.get("url") if isinstance(info, dict) else info
            if not inc_url:
                continue
            rel_clean = str(rel).lstrip("/")
            dest = asset_subdir / rel_clean
            _download(inc_url, dest, timeout=90)
    return str(main_dest)

def _pick_model(keywords, r):
    cat = _model_catalog()
    kws = [k.lower() for k in keywords]
    matches = []
    for aid, info in cat.items():
        blob = " ".join([aid, info.get("name", "")] + info.get("categories", []) + info.get("tags", [])).lower()
        if any(k in blob for k in kws):
            if any(skip in blob for skip in ("character", "human", "car", "vehicle", "food")):
                continue
            matches.append(aid)
    if not matches:
        return None
    aid = r.choice(sorted(matches))
    sub = ASSET_DIR / aid
    sub.mkdir(parents=True, exist_ok=True)
    try:
        files = _get_json(f"{API}/files/{aid}", timeout=25)
        for fmt in ("gltf", "fbx", "blend"):
            node = files.get(fmt)
            if not isinstance(node, dict):
                continue
            res_node = node.get("1k") or node.get("2k")
            if not isinstance(res_node, dict):
                if node and all(isinstance(v, dict) for v in node.values()):
                    res_node = next(iter(node.values()))
                else:
                    continue
            for subkey in (fmt, "glb", "gltf", "fbx", "blend"):
                entry = res_node.get(subkey)
                if isinstance(entry, dict) and entry.get("url"):
                    saved = _download_model_entry(aid, entry, sub)
                    if saved:
                        return {"path": saved, "id": aid, "kind": keywords[0] if keywords else "prop"}
    except Exception:
        pass
    return None

def fetch_for_setting(setting: dict, env_type: str, seed: int = 0):
    """Download (cached) CC0 Poly Haven HDRI + models. Never raises."""
    r = rng(seed, env_type, setting.get("name", ""))
    result = {"hdri": None, "models": []}
    try:
        tags = setting.get("hdri", []) or ["night", "moon"]
        result["hdri"] = _pick_hdri(tags, r)
    except Exception:
        pass
    try:
        kws = setting.get("models", []) or ["tree", "rock", "lantern"]
        picked = []
        for kw in kws:
            m = _pick_model([kw], r)
            if m:
                m["kind"] = kw
                picked.append(m)
            if len(picked) >= 2:
                break
        result["models"] = picked
    except Exception:
        pass
    return result
