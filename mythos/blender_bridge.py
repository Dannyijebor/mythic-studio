import json, subprocess, tempfile, os, shutil
from pathlib import Path
from . import config as C

def blender_bin():
    p = os.environ.get("BLENDER_BIN")
    if p and Path(p).exists(): return p
    p = shutil.which("blender")
    if p: return p
    for c in ("/opt/blender/blender", str(C.VENDOR / "blender" / "blender")):
        if Path(c).exists(): return c
    raise RuntimeError("Blender binary not found")

def run_blender(mode, payload, timeout=1200):
    script = C.ROOT / "blender" / "studio_blender.py"
    fd, cfg = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump({"mode": mode, **payload}, f)
    try:
        cmd = [blender_bin(), "--background", "--factory-startup", "-noaudio",
               "--python-exit-code", "1", "--python", str(script), "--", cfg]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out = "\n".join(r.stdout.splitlines()[-12:])
        return r.returncode == 0, out, r.stderr[-1500:]
    except subprocess.TimeoutExpired:
        return False, "", f"blender timeout {timeout}s"
    finally:
        try: os.unlink(cfg)
        except: pass
