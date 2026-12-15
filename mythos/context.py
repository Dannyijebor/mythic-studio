import time, json
from . import config as C
from .util import write_json
from .blender_bridge import run_blender

class Context:
    def __init__(self, job_id, title, profile, seed=0):
        self.job_id = job_id
        self.title = title
        self.profile = profile
        self.seed = seed
        self.state = {}
        self.logs = []
        self.job_dir = C.JOBS / job_id
        self.job_dir.mkdir(parents=True, exist_ok=True)
        self.t0 = time.time()

    def log(self, msg):
        line = f"[{time.time() - self.t0:7.1f}s] {msg}"
        self.logs.append(line)
        print(line, flush=True)

    def save_json(self, name, obj):
        return write_json(self.job_dir / name, obj)

    def blender(self, mode, payload, timeout=1200):
        return run_blender(mode, payload, timeout=timeout)
