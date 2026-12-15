import random, hashlib, json, subprocess, shutil
from pathlib import Path

def rng(seed, *parts):
    h = hashlib.sha256(("|".join(str(p) for p in parts)).encode()).hexdigest()[:16]
    return random.Random(int(h, 16) ^ int(seed or 0))

def sh(cmd, cwd=None, timeout=600, input_text=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, input=input_text)

def ffmpeg_bin():
    p = shutil.which("ffmpeg")
    if not p: raise RuntimeError("ffmpeg missing")
    return p

def media_info(path):
    r = sh(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)], timeout=60)
    if r.returncode != 0: return {}
    try: j = json.loads(r.stdout)
    except: return {}
    info = {"duration": 0.0, "width": 0, "height": 0, "vcodec": "", "acodec": "", "size": 0}
    try:
        info["duration"] = float(j["format"]["duration"])
        info["size"] = int(j["format"].get("size", 0))
    except: pass
    for s in j.get("streams", []):
        if s.get("codec_type") == "video" and not info["vcodec"]:
            info["vcodec"] = s.get("codec_name", "")
            info["width"] = int(s.get("width", 0))
            info["height"] = int(s.get("height", 0))
        if s.get("codec_type") == "audio" and not info["acodec"]:
            info["acodec"] = s.get("codec_name", "")
    return info

def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, default=str))
    return str(path)
