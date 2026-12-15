import subprocess, shutil, wave, os, struct, math
from pathlib import Path
import numpy as np
from . import config as C

VOICES = {"narrator": "en_US-lessac-medium",
          "protagonist": "en_US-ryan-high",
          "antagonist": "en_US-joe-medium"}

def synth(text, voice_id, out_wav):
    model = C.PIPER_VOICES / f"{VOICES.get(voice_id, 'en_US-lessac-medium')}.onnx"
    pbin = os.environ.get("PIPER_BIN") or shutil.which("piper") or str(C.VENDOR / "piper" / "piper")
    if Path(pbin).exists() and model.exists():
        env = os.environ.copy()
        env["LD_LIBRARY_PATH"] = str(Path(pbin).parent) + ":" + env.get("LD_LIBRARY_PATH", "")
        ed = Path(pbin).parent / "espeak-ng-data"
        if ed.exists():
            env["ESPEAK_DATA_PATH"] = str(ed)
        r = subprocess.run([pbin, "--model", str(model), "--output_file", str(out_wav)],
                           input=text.encode("utf-8"), capture_output=True, env=env,
                           cwd=str(Path(pbin).parent), timeout=90)
        if r.returncode == 0 and Path(out_wav).exists() and Path(out_wav).stat().st_size > 1000:
            return "piper"
    eb = shutil.which("espeak-ng") or shutil.which("espeak")
    if eb:
        ev = {"narrator": "en+f3", "protagonist": "en+m3", "antagonist": "en+m7"}.get(voice_id, "en+f3")
        subprocess.run([eb, "-w", str(out_wav), "-s", "150", "-v", ev, text], check=True, timeout=60)
        return "espeak"
    raise RuntimeError("No TTS engine (piper/espeak-ng)")

def wav_duration(p):
    with wave.open(str(p), "rb") as w:
        return w.getnframes() / float(w.getframerate())

def write_pcm(path, arr, sr=22050):
    arr = np.clip(arr, -1.0, 1.0)
    pcm = (arr * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return str(path)

def make_music(path, dur, mood_idx=0):
    sr = 22050
    n = max(1, int(dur * sr))
    t = np.arange(n) / sr
    chords = [
        [110.0, 130.81, 164.81],     # A minor
        [98.0, 123.47, 146.83],      # G major-ish dark
        [130.81, 155.56, 196.0],     # C minor
    ]
    f = chords[mood_idx % len(chords)]
    pad = (0.09*np.sin(2*np.pi*f[0]*t) +
           0.07*np.sin(2*np.pi*f[1]*t + 0.5) +
           0.06*np.sin(2*np.pi*f[2]*t + 1.0))
    pad *= (0.6 + 0.4*np.sin(2*np.pi*0.15*t))
    arp = 0.05*np.sin(2*np.pi*f[2]*2*t)*(np.sin(2*np.pi*2.0*t) > 0.7)
    sig = pad + arp
    fade = min(int(0.4*sr), n // 4)
    if fade > 10:
        sig[:fade] *= np.linspace(0, 1, fade)
        sig[-fade:] *= np.linspace(1, 0, fade)
    return write_pcm(path, sig, sr)

def make_sfx(path, kind="boom"):
    sr = 22050
    if kind == "boom":
        n = int(0.45 * sr); t = np.arange(n)/sr
        sig = 0.35*np.sin(2*np.pi*(90*np.exp(-t*3))*t)*np.exp(-t*5)
    elif kind == "magic":
        n = int(0.6 * sr); t = np.arange(n)/sr
        sig = 0.25*np.sin(2*np.pi*(440 + 880*np.exp(-t*4))*t)*np.exp(-t*3)
    elif kind == "step":
        n = int(0.18 * sr); t = np.arange(n)/sr
        sig = 0.2*np.sin(2*np.pi*120*t)*np.exp(-t*18)
    else:
        n = int(0.3 * sr); t = np.arange(n)/sr
        sig = 0.2*np.sin(2*np.pi*200*t)*np.exp(-t*8)
    return write_pcm(path, sig, sr)
