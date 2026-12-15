import sys, json, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b_char, b_env, b_rig_anim, b_render

CFG = json.load(open(sys.argv[sys.argv.index("--") + 1]))
MODE = CFG.get("mode")

try:
    if MODE == "char":
        b_char.build_char(CFG)
    elif MODE == "env":
        b_env.build_env(CFG)
    elif MODE == "prop":
        b_char.build_prop(CFG)
    elif MODE == "rig":
        b_rig_anim.rig_char(CFG)
    elif MODE == "anim":
        b_rig_anim.animate_char(CFG)
    elif MODE == "render":
        b_render.render_scene(CFG)
    else:
        raise ValueError(f"unknown mode {MODE}")
except Exception:
    traceback.print_exc()
    sys.exit(1)
