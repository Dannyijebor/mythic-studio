import sys, json, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_char_fbx, b_anim_fbx, b_spatial_env, b_cine_camera

CFG = json.load(open(sys.argv[sys.argv.index("--") + 1]))
MODE = CFG.get("mode")
try:
    if MODE == "char": b_char_fbx.build_char(CFG)
    elif MODE == "prop": b_char_fbx.build_prop(CFG)
    elif MODE == "rig": b_anim_fbx.rig_char(CFG)
    elif MODE == "anim": b_anim_fbx.animate_char(CFG)
    elif MODE == "env": b_spatial_env.build_env(CFG)
    elif MODE == "render": b_cine_camera.render_scene(CFG)
    else: raise ValueError(f"unknown mode {MODE}")
except Exception:
    traceback.print_exc()
    sys.exit(1)
