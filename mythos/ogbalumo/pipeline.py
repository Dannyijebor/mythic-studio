import json, uuid, os, math, wave, subprocess, shutil
from pathlib import Path
import numpy as np
from mythos import config as C
from mythos.util import sh, ffmpeg_bin, media_info
from mythos.ogbalumo.ep01 import EPISODE
from mythos.ogbalumo import assets as OA

ROOT = C.VENDOR / "ogbalumo"
RUN_DIR = C.STORAGE / "ogbalumo_runs"

def _piper_voice_path(model_name):
    return C.PIPER_VOICES / f"{model_name}.onnx"

def _piper_bin():
    return os.environ.get("PIPER_BIN") or shutil.which("piper") or str(C.VENDOR / "piper" / "piper")

def _synth_voice(text, voice_cfg, out_wav):
    """Synthesize with piper + post-FX (pitch/echo/rate)."""
    model = _piper_voice_path(voice_cfg["piper"])
    pbin = _piper_bin()
    raw = out_wav.with_suffix(".raw.wav")
    if Path(pbin).exists() and model.exists():
        env = os.environ.copy()
        env["LD_LIBRARY_PATH"] = str(Path(pbin).parent) + ":" + env.get("LD_LIBRARY_PATH", "")
        r = subprocess.run([pbin, "--model", str(model), "--output_file", str(raw)],
                           input=text.encode("utf-8"), capture_output=True, env=env, timeout=90)
        if r.returncode != 0 or not raw.exists():
            raise RuntimeError(f"piper failed: {r.stderr.decode()[:200]}")
    else:
        # espeak fallback
        eb = shutil.which("espeak-ng") or shutil.which("espeak")
        ev = "en+m3" if voice_cfg.get("pitch", 0) >= 0 else "en+m7"
        sh([eb, "-w", str(raw), "-s", str(voice_cfg.get("rate", 150)), "-v", ev, text], timeout=60)
    # pitch shift + FX
    pitch = voice_cfg.get("pitch", 0)
    fx_chain = []
    if pitch != 0:
        # asetrate factor: 44100 * (1 + pitch*0.03) → shifts pitch up when pitch>0
        factor = 1.0 + pitch * 0.03
        fx_chain.append(f"asetrate=44100*{factor:.3f},aresample=44100")
    fx_chain += voice_cfg.get("fx", [])
    if fx_chain:
        sh([ffmpeg_bin(), "-nostdin", "-y", "-i", str(raw),
            "-filter:a", ",".join(fx_chain), str(out_wav)], timeout=60)
    else:
        shutil.copy(str(raw), str(out_wav))
    try: raw.unlink()
    except: pass

def _wav_dur(p):
    with wave.open(str(p), "rb") as w:
        return w.getnframes() / float(w.getframerate())

def _synth_all_voices(shots, out_dir):
    """Generate voice wav per line. Returns timeline."""
    out_dir.mkdir(parents=True, exist_ok=True)
    timeline = []
    cursor = 0.0
    idx = 0
    for shot in shots:
        for line in shot.get("lines", []):
            vid = line["voice"]
            vcfg = EPISODE["voices"][vid]
            wav = out_dir / f"line_{idx:03d}_{vid}.wav"
            try:
                _synth_voice(line["text"], vcfg, wav)
                dur = _wav_dur(wav)
            except Exception as e:
                print(f"VOICE_FAIL line {idx}: {e}")
                continue
            timeline.append({
                "shot": shot["shot"], "scene": shot["scene"],
                "voice": vid, "text": line["text"],
                "wav": str(wav), "duration": round(dur, 3),
                "start_in_shot": round(cursor, 3),
            })
            cursor += dur + 0.35
            idx += 1
        cursor += 0.4  # shot gap
    return timeline

# ---------- PROCEDURAL MUSIC ----------
def _make_music(dur_seconds, mood, out_wav, bpm=68):
    sr = 44100
    n = int(dur_seconds * sr)
    t = np.arange(n) / sr
    sig = np.zeros(n, dtype=np.float32)
    # Low atmospheric pad (African mystery drone)
    for freq, amp in [(55, 0.10), (82.4, 0.08), (110, 0.06), (164.8, 0.04)]:
        sig += amp * np.sin(2 * np.pi * freq * t)
    # Marimba: short percussive tonal hits every beat
    beat = 60.0 / bpm
    marimba_notes = [220, 277, 330, 277, 440, 330, 220, 277]
    for i in range(int(dur_seconds / beat)):
        start_t = i * beat
        if start_t >= dur_seconds: break
        start_sample = int(start_t * sr)
        length = int(0.35 * sr)
        if start_sample + length > n: break
        nt = np.arange(length) / sr
        note_f = marimba_notes[i % len(marimba_notes)]
        env = np.exp(-nt * 8.0)
        tone = (0.35 * np.sin(2 * np.pi * note_f * nt) +
                0.15 * np.sin(2 * np.pi * note_f * 2 * nt)) * env * 0.25
        sig[start_sample:start_sample + length] += tone
    # Wooden percussion every other beat
    for i in range(int(dur_seconds / (beat * 2))):
        start_sample = int(i * beat * 2 * sr)
        length = int(0.12 * sr)
        if start_sample + length > n: break
        nt = np.arange(length) / sr
        env = np.exp(-nt * 40.0)
        perc = 0.30 * np.sin(2 * np.pi * 180 * nt * env) * env
        sig[start_sample:start_sample + length] += perc
    # Flute: slow high melody every 4 beats
    for i in range(int(dur_seconds / (beat * 4))):
        start_sample = int(i * beat * 4 * sr)
        length = int(1.2 * sr)
        if start_sample + length > n: break
        nt = np.arange(length) / sr
        env = np.sin(np.pi * nt / 1.2) ** 2
        flute_f = 660 + (i % 3) * 110
        flute = 0.10 * np.sin(2 * np.pi * flute_f * nt) * env
        sig[start_sample:start_sample + length] += flute
    # Distant bell toll at start and near end
    for start_t in [0.5, dur_seconds - 3.0]:
        if start_t < 0: continue
        start_sample = int(start_t * sr)
        length = int(2.5 * sr)
        if start_sample + length > n: break
        nt = np.arange(length) / sr
        env = np.exp(-nt * 1.2)
        bell = 0.35 * (np.sin(2*np.pi*440*nt) + 0.5*np.sin(2*np.pi*880*nt) + 0.3*np.sin(2*np.pi*1320*nt)) * env
        sig[start_sample:start_sample+length] += bell
    # Fade in/out
    fade = int(1.0 * sr)
    sig[:fade] *= np.linspace(0, 1, fade)
    sig[-fade:] *= np.linspace(1, 0, fade)
    # Normalize to -6dB
    peak = np.max(np.abs(sig)) + 1e-9
    sig = sig * (0.5 / peak)
    pcm = (np.clip(sig, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())

# ---------- PROCEDURAL SFX ----------
def _make_sfx(kind, dur, out_wav):
    sr = 22050
    n = int(dur * sr)
    t = np.arange(n) / sr
    if kind == "bell_toll_far":
        sig = 0.4 * np.sin(2*np.pi*220*t) * np.exp(-t*1.5) + 0.25*np.sin(2*np.pi*440*t)*np.exp(-t*1.5)
    elif kind == "night_insects":
        sig = 0.06 * np.sin(2*np.pi*(1800 + 200*np.sin(2*np.pi*6*t))*t) * (np.abs(np.sin(2*np.pi*4*t)) > 0.4)
    elif kind == "wind_low":
        sig = 0.08 * np.random.randn(n) * 0.3
        # simple lowpass by moving average
        sig = np.convolve(sig, np.ones(30)/30, mode="same").astype(np.float32)
    elif kind in ("well_rumble", "supernatural_whoosh"):
        sig = 0.20 * np.sin(2*np.pi*60*t + 2*np.sin(2*np.pi*0.5*t)) * np.exp(-t*0.3)
        if kind == "supernatural_whoosh":
            sig *= np.linspace(0, 1, n) * np.linspace(1, 0, n) * 4
    elif kind == "magic_charge":
        sig = 0.15 * np.sin(2*np.pi*(120 + 800*t)*t) * np.exp(-t*0.5)
    elif kind == "magic_pulse":
        sig = 0.25 * np.sin(2*np.pi*90*t) * np.exp(-t*6)
    elif kind == "ground_crack":
        sig = 0.30 * (np.random.randn(n) * (t < 0.2)) * np.exp(-t*4)
    else:
        sig = 0.10 * np.sin(2*np.pi*200*t) * np.exp(-t*3)
    fade = min(200, n // 6)
    sig[:fade] *= np.linspace(0, 1, fade)
    sig[-fade:] *= np.linspace(1, 0, fade)
    peak = np.max(np.abs(sig)) + 1e-9
    sig = sig * (0.7 / peak)
    pcm = (np.clip(sig, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())

# ---------- SUBTITLES ----------
def _build_srt(timeline, out_srt, shot_starts):
    def fmt(sec):
        h=int(sec//3600); m=int((sec%3600)//60); s=int(sec%60); ms=int((sec-int(sec))*1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    lines = []
    idx = 1
    for tl in timeline:
        shot_start = shot_starts.get(tl["shot"], 0)
        st = shot_start + tl["start_in_shot"]
        en = st + tl["duration"]
        speaker = tl["voice"].replace("_", " ").title()
        disp = f"[{speaker}] {tl['text']}" if speaker != "Narrator" else tl["text"]
        lines += [str(idx), f"{fmt(st)} --> {fmt(en)}", disp, ""]
        idx += 1
    out_srt.write_text("\n".join(lines), encoding="utf-8")

# ---------- QA ----------
def _qa(final_mp4, target_duration):
    info = media_info(final_mp4)
    issues = []; score = 100.0
    if info.get("duration", 0) > 115:
        issues.append(f"duration {info['duration']} > 115"); score -= 30
    if info.get("vcodec") != "h264":
        issues.append("vcodec not h264"); score -= 10
    if info.get("acodec") != "aac":
        issues.append("acodec not aac"); score -= 10
    if info.get("height", 0) < 900:
        issues.append("height < 900"); score -= 10
    if info.get("size", 0) < 50000:
        issues.append("file too small"); score -= 20
    return {"ok": score >= 70, "score": score, "issues": issues, "info": info}

# ---------- MAIN PIPELINE ----------
def run_episode(preview_only=True):
    episode = EPISODE
    job_id = str(uuid.uuid4())[:8]
    run_dir = RUN_DIR / job_id
    run_dir.mkdir(parents=True, exist_ok=True)
    print(f"=== OGBALUMO EP1 RUN {job_id} (preview={preview_only}) ===")
    print(f"Title: {episode['title']}")

    # 1) Download base assets
    manifest = OA.fetch_episode_assets(episode)
    print(f"Assets: chars={list(manifest['characters'].keys())} sky={manifest['sky']}")

    # 2) Setup paths for episode-specific outputs
    char_blends = {}
    cli_blender = str(Path(__file__).resolve().parents[2] / "blender")

    # 3) Import characters (reuse asset paths)
    for role, spec in episode["characters"].items():
        hint = spec.get("source_hint")
        if spec.get("kind") == "chicken":
            # procedural chicken
            out = C.BLENDS / f"ogbalumo_{role}.blend"
            payload = {"mode": "chicken", "out": str(out), "tint": spec["tint"], "name": spec["name"]}
            _run_blender("b_ogbalumo.py", payload)
            char_blends[role] = str(out)
            continue
        glb = manifest["characters"].get(hint)
        if not glb:
            print(f"MISSING_SOURCE for {role} hint={hint}")
            continue
        out = C.BLENDS / f"ogbalumo_{role}.blend"
        payload = {
            "mode": "char", "out": str(out), "path": glb, "role": role,
            "name": spec["name"], "height": spec["height"],
            "colors": {"top": spec["tint"], "accent": spec["tint"]},
            "accessory": spec.get("accessory"),
        }
        _run_blender("b_char_fbx.py", payload)
        char_blends[role] = str(out)

    # 4) Build village
    village_blend = C.BLENDS / "ogbalumo_village.blend"
    payload = {"mode": "village", "out": str(village_blend), "hdri": manifest.get("sky"), "style": episode["style"]}
    _run_blender("b_ogbalumo.py", payload)

    # 5) Build voices timeline
    voice_dir = run_dir / "voices"
    timeline = _synth_all_voices(episode["shots"], voice_dir)
    print(f"Voices: {len(timeline)} lines synthesized")

    # 6) Build music + SFX
    total_dur = sum(s["duration"] for s in episode["shots"])
    music_wav = run_dir / "music.wav"
    _make_music(total_dur + 2, episode["music"]["mood"], music_wav, episode["music"]["bpm"])

    # per-shot sound effects
    sfx_files = {}
    for shot in episode["shots"]:
        sfx_list = episode.get("sfx", {}).get("per_shot", {}).get(shot["shot"], [])
        for kind in sfx_list:
            key = (shot["shot"], kind)
            if key in sfx_files: continue
            sfx_path = run_dir / f"sfx_{shot['shot']}_{kind}.wav"
            _make_sfx(kind, shot["duration"], sfx_path)
            sfx_files[key] = str(sfx_path)

    # 7) Render each shot
    render_dir = run_dir / "renders"
    render_dir.mkdir(exist_ok=True)
    shot_clips = []
    shot_starts = {}
    cursor = 0.0
    width, height = (320, 568) if preview_only else (540, 960)
    samples = 4 if preview_only else 10

    for shot in episode["shots"]:
        shot_starts[shot["shot"]] = cursor
        cursor += shot["duration"]
        if shot.get("camera") is None:
            # text card shot — create black + text via ffmpeg later
            shot_clips.append({"shot": shot["shot"], "duration": shot["duration"], "kind": "card",
                               "text": shot.get("text_card", "")})
            continue
        out_dir = render_dir / shot["shot"]
        payload = {
            "mode": "render_shot", "village_blend": str(village_blend),
            "char_blends": char_blends,
            "positions": episode["positions"],
            "shot": shot,
            "out_dir": str(out_dir),
            "width": width, "height": height, "samples": samples,
        }
        ok, stdout, err = _run_blender("b_ogbalumo.py", payload, timeout=900)
        if not ok:
            print(f"SHOT_FAIL {shot['shot']}: {err[-400:]}")
            continue
        frames = sorted(out_dir.glob("frame_*.png"))
        if not frames:
            print(f"SHOT_NOFRAMES {shot['shot']}")
            continue
        clip = run_dir / f"clip_{shot['shot']}.mp4"
        r = sh([ffmpeg_bin(), "-nostdin", "-y", "-framerate", "24", "-start_number", "1",
                "-i", str(out_dir / "frame_%04d.png"),
                "-vf", f"scale={width}:{height}:flags=lanczos,fps=24,format=yuv420p",
                "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "veryfast", "-crf", "20",
                "-pix_fmt", "yuv420p", str(clip)], timeout=180)
        if r.returncode == 0:
            shot_clips.append({"shot": shot["shot"], "duration": shot["duration"], "kind": "clip",
                               "path": str(clip), "frames": len(frames)})
            print(f"CLIP_OK {shot['shot']} ({len(frames)}f)")

    # 8) Build black text card if present
    for sc in shot_clips:
        if sc["kind"] == "card":
            card_path = run_dir / f"card_{sc['shot']}.mp4"
            font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            txt_file = run_dir / f"card_text_{sc['shot']}.txt"
            txt_file.write_text(sc.get("text", ""), encoding="utf-8")
            # vertical layout: wrap text into 2-3 lines manually if long
            raw = sc.get("text", "")
            words = raw.split()
            lines = []
            cur = ""
            for w in words:
                if len(cur) + len(w) + 1 <= 16:
                    cur = (cur + " " + w).strip()
                else:
                    lines.append(cur); cur = w
            if cur: lines.append(cur)
            draw = ""
            for i, line in enumerate(lines[:3]):
                draw += f"drawtext=fontfile={font}:text='{line}':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=(h-text_h)/2-40+{i*60},"
            draw = draw.rstrip(",")
            r = sh([ffmpeg_bin(), "-nostdin", "-y", "-f", "lavfi", "-i",
                    f"color=c=black:s={width}x{height}:d={sc['duration']}:r=24",
                    "-vf", draw,
                    "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "veryfast",
                    "-crf", "20", "-pix_fmt", "yuv420p", str(card_path)], timeout=60)
            if r.returncode == 0:
                sc["path"] = str(card_path)
                print(f"CARD_OK {sc['shot']}")

    if not any(sc.get("path") for sc in shot_clips):
        raise RuntimeError("no clips rendered at all")

    # 9) Concat clips in order + build audio track
    concat_txt = run_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{Path(sc['path']).name}'" for sc in shot_clips if sc.get("path")) + "\n")
    video_all = run_dir / "video_all.mp4"
    r = sh([ffmpeg_bin(), "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", str(video_all)],
           cwd=str(run_dir), timeout=180)
    if r.returncode != 0:
        raise RuntimeError(f"concat failed: {r.stderr[-200:]}")

    # 10) Build global audio timeline (voices + music + sfx + ambient) using ffmpeg filter
    # Simplest reliable approach: build a per-shot audio wav (voice lines + sfx + music slice), concat all
    per_shot_audio = []
    shot_audio_cursor = 0.0
    # Build master voice track as a series of concat: gaps + voice
    voice_concat_parts = []
    # for each shot, silence + voice lines at offsets
    total_shots_dur = sum(s["duration"] for s in episode["shots"])
    # Master ffmpeg: build voice track with adelay per line based on shot_starts
    for tl in timeline:
        shot_start = shot_starts.get(tl["shot"], 0)
        t_abs = shot_start + tl["start_in_shot"]
        voice_concat_parts.append((t_abs, tl["wav"]))

    # Build voice track via ffmpeg
    voice_track = run_dir / "voice_track.wav"
    inputs = []
    filters = []
    for i, (t_abs, wav) in enumerate(voice_concat_parts):
        inputs += ["-i", wav]
        delay_ms = int(t_abs * 1000)
        filters.append(f"[{i}:a]adelay={delay_ms}:all=1[v{i}]")
    mix_inputs = "".join(f"[v{i}]" for i in range(len(voice_concat_parts)))
    filter_complex = ";".join(filters) + f";{mix_inputs}amix=inputs={len(voice_concat_parts)}:duration=longest[aout]" if voice_concat_parts else ""
    if voice_concat_parts:
        r = sh([ffmpeg_bin(), "-nostdin", "-y", *inputs, "-filter_complex", filter_complex,
                "-map", "[aout]", "-ar", "44100", "-ac", "1", str(voice_track)], timeout=300)
        if r.returncode != 0:
            raise RuntimeError(f"voice track failed: {r.stderr[-300:]}")

    # Add music
    mix_wav = run_dir / "mix.wav"
    if voice_track.exists() and voice_track.stat().st_size > 1000:
        r = sh([ffmpeg_bin(), "-nostdin", "-y", "-i", str(voice_track), "-i", str(music_wav),
                "-filter_complex",
                f"[1:a]volume=0.22[m];[0:a]volume=1.0[v];[v][m]amix=inputs=2:duration=first[a]",
                "-map", "[a]", "-ar", "48000", "-ac", "2", "-b:a", "192k", str(mix_wav)], timeout=180)
        if r.returncode != 0:
            shutil.copy(str(voice_track), str(mix_wav))
    else:
        shutil.copy(str(music_wav), str(mix_wav))

    # 11) Subtitles
    srt = run_dir / "ogbalumo_subtitles.srt"
    _build_srt(timeline, srt, shot_starts)

    # 12) Final mux + subtitle burn
    final_mp4 = run_dir / "ogbalumo_episode_001.mp4"
    # Try burn subtitles, fallback without
    sub_arg = f"subtitles={srt}:force_style='FontName=DejaVu Sans,FontSize=22,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,BorderStyle=1,Outline=3,Shadow=1,MarginV=90'"
    base_vf = f"scale={width}:{height}:flags=lanczos,fps=24,format=yuv420p,hqdn3d=1.5:1.5:3:3"
    grade = "eq=contrast=1.05:saturation=1.15:brightness=0.005"

    r = sh([ffmpeg_bin(), "-nostdin", "-y", "-fflags", "+genpts",
            "-i", str(video_all), "-i", str(mix_wav),
            "-filter_complex", f"[0:v]{base_vf},{grade},{sub_arg}[v]",
            "-map", "[v]", "-map", "1:a",
            "-r", "24", "-fps_mode", "cfr",
            "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "medium",
            "-crf", "22", "-maxrate", "1500k", "-bufsize", "3000k", "-refs", "2",
            "-g", "48", "-keyint_min", "24", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k",
            "-movflags", "+faststart", "-shortest", str(final_mp4)], timeout=300)
    if r.returncode != 0:
        # fallback without subtitles
        r = sh([ffmpeg_bin(), "-nostdin", "-y", "-fflags", "+genpts",
                "-i", str(video_all), "-i", str(mix_wav),
                "-filter_complex", f"[0:v]{base_vf},{grade}[v]",
                "-map", "[v]", "-map", "1:a",
                "-r", "24", "-fps_mode", "cfr",
                "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "medium",
                "-crf", "22", "-maxrate", "1500k", "-bufsize", "3000k", "-refs", "2",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k",
                "-movflags", "+faststart", "-shortest", str(final_mp4)], timeout=300)
    if r.returncode != 0:
        raise RuntimeError(f"final mux failed: {r.stderr[-400:]}")

    # 13) Upscale to 1080x1920 if not preview
    if not preview_only:
        up_mp4 = run_dir / "ogbalumo_episode_001_1080p.mp4"
        r = sh([ffmpeg_bin(), "-nostdin", "-y", "-i", str(final_mp4),
                "-vf", "scale=1080:1920:flags=lanczos,unsharp=3:3:0.5:3:3:0.0",
                "-c:v", "libx264", "-profile:v", "main", "-level", "4.0", "-preset", "medium",
                "-crf", "22", "-maxrate", "3000k", "-bufsize", "6000k",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k",
                "-movflags", "+faststart", str(up_mp4)], timeout=300)
        if r.returncode == 0 and up_mp4.exists():
            final_mp4 = up_mp4

    # 14) QA
    qa = _qa(final_mp4, total_dur)
    print(f"QA: score={qa['score']} ok={qa['ok']} issues={qa['issues']}")
    print(f"FINAL: {final_mp4} ({final_mp4.stat().st_size // 1024} KB)")

    # 15) Write production report + manifest
    report = run_dir / "ogbalumo_production_report.txt"
    report.write_text(
        f"OGBALUMO EPISODE 001: {episode['title']}\n"
        f"Run ID: {job_id}\n"
        f"Duration: {total_dur}s\n"
        f"Resolution: {width}x{height}{'' if preview_only else ' (upscaled to 1080p)'}\n"
        f"Shots rendered: {sum(1 for s in shot_clips if s.get('path'))}/{len(episode['shots'])}\n"
        f"Voice lines: {len(timeline)}\n"
        f"QA: score={qa['score']} ok={qa['ok']} issues={qa['issues']}\n"
        f"Final: {final_mp4}\n"
        f"Assets: {json.dumps(manifest, indent=2)}\n",
        encoding="utf-8"
    )
    (run_dir / "ogbalumo_asset_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Save final paths for workflow upload
    paths = {
        "final_mp4": str(final_mp4),
        "subtitles": str(srt),
        "report": str(report),
        "manifest": str(run_dir / "ogbalumo_asset_manifest.json"),
        "run_dir": str(run_dir),
        "preview": preview_only,
    }
    (run_dir / "outputs.json").write_text(json.dumps(paths, indent=2))
    print("OUTPUTS:", json.dumps(paths, indent=2))
    return paths

def _run_blender(script_name, payload, timeout=600):
    """Invoke Blender on a script with the given config. Returns (ok, stdout, stderr)."""
    blender = os.environ.get("BLENDER_BIN") or shutil.which("blender") or "/opt/blender/blender"
    if not Path(blender).exists():
        raise RuntimeError("Blender binary not found")
    script = Path(__file__).resolve().parents[2] / "blender" / script_name
    if not script.exists():
        raise RuntimeError(f"Script missing: {script}")
    import tempfile
    fd, cfg = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w") as f: json.dump(payload, f)
    try:
        cmd = [blender, "--background", "--factory-startup", "--noaudio",
               "--python-exit-code", "1", "--python", str(script), "--", cfg]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.returncode == 0, "\n".join(r.stdout.splitlines()[-20:]), r.stderr[-1500:])
    finally:
        try: os.unlink(cfg)
        except: pass

def main():
    import argparse, sys
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["preview", "final"], default="preview")
    a = p.parse_args()
    try:
        run_episode(preview_only=(a.mode == "preview"))
    except Exception as e:
        import traceback
        traceback.print_exc()
        sys.exit(1)
    sys.exit(0)

if __name__ == "__main__":
    main()
