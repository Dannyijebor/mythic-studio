import argparse, uuid, os, json, sys, sys, sys
from .context import Context
from .engines_30 import e30_orchestrate

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--title", default="Untitled Mythos")
    p.add_argument("--profile", default="SHORT_ANIME")
    p.add_argument("--seed", type=int, default=None)
    a = p.parse_args()
    seed = a.seed if a.seed is not None else int.from_bytes(os.urandom(4), "little")
    ctx = Context(str(uuid.uuid4()), a.title, a.profile, seed)
    res = e30_orchestrate(ctx)
    print(json.dumps({"ok": res.ok, "score": res.score, "data": res.data}, indent=2, default=str))
    sys.exit(0 if res.ok else 1)

if __name__ == "__main__":
    main()
