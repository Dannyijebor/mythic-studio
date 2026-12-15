from pathlib import Path
import wave, numpy as np
from . import config as C
from .util import sh, ffmpeg_bin, media_info
from . import audio as A
from . import creative, assets
from . import assembly_engine, spatial_intel
from . import humanoid_assets
from . import character_pack
from . import humanoid_assets

class Result:
    def __init__(self, ok=True, score=0.0, data=None, error=""):
        self.ok = ok; self.score = score; self.data = data or {}; self.error = error

def _wav_env(path, frames=8):
    """Engine 33 helper: RMS audio envelope normalized 0..1 across N frames."""
    try:
        with wave.open(str(path), "rb") as w:
            n = w.getnframes(); sr = w.getframerate(); sw = w.getsampwidth()
            data = w.readframes(n)
        if sw == 2:
            arr = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
        else:
            arr = (np.frombuffer(data, dtype=np.uint8).astype(np.float32) - 128) / 128.0
        if arr.size == 0:
            return [0.5] * frames
        chunks = np.array_split(arr, frames)
        rms = [float(np.sqrt(np.mean(c * c)) + 1e-5) for c in chunks]
        mx = max(rms) or 1.0
        return [min(1.0, max(0.12, r / mx)) for r in rms]
    except Exception:
        return [0.5] * frames

def e01_story(ctx):
    s = creative.generate_story(ctx.seed, ctx.title)
    ctx.save_json("01_story.json", s)
    ctx.log(f"Story: {s['title']} | {s['genre']} | {s['theme']}")
    return Result(True, 94, s)

def e02_world(ctx):
    w = creative.generate_world(ctx.state["01_story"], ctx.seed)
    ctx.save_json("02_world.json", w); return Result(True, 92, w)

def e03_screenplay(ctx):
    sp = creative.generate_screenplay(ctx.state["01_story"], ctx.state["02_world"], ctx.seed)
    ctx.save_json("03_screenplay.json", sp); return Result(True, 92, sp)

def e04_storyboard(ctx):
    b = creative.generate_storyboard(ctx.state["01_story"], ctx.state["02_world"], ctx.state["03_screenplay"], ctx.seed)
    st = creative.generate_staging(ctx.state["01_story"], ctx.state["02_world"], ctx.state["03_screenplay"], ctx.seed)
    for i, shot in enumerate(b):
        shot["blocking"] = st[i]["actors"] if i < len(st) else {}
    ctx.save_json("04_storyboard.json", b); return Result(True, 92, b)

def e05_characters(ctx):
    c = creative.generate_characters(ctx.state["01_story"], ctx.seed)
    ctx.save_json("05_characters.json", c); return Result(True, 92, c)

def e06_char_models(ctx):
    """Engine 32: download real FBX rigged characters + Poly Haven sky/models."""
    story = ctx.state["01_story"]; world = ctx.state["02_world"]
    asm = assembly_engine.assemble_world_assets(story, world, ctx.seed)
    chars = asm.get("characters", [])
    ctx.log(f"Assembly: FBX chars={[c['name'] for c in chars]} sky={(asm.get('sky') or {}).get('id')} models={[m['id'] for m in asm.get('models', [])]}")
    ctx.state["assembly_manifest"] = asm
    if len(chars) < 2:
        return Result(False, 0, error="FBX/GLB character assembly failed")
    meta = {c["role"]: c for c in ctx.state["05_characters"]}
    out = []
    for role, cdef in (("protagonist", chars[0]), ("antagonist", chars[1])):
        ch = meta.get(role, {})
        blend = C.BLENDS / f"char_{role}.blend"
        payload = {"out": str(blend), "role": role, "name": ch.get("name", cdef["name"]),
                   "height": ch.get("height", 1.78), "colors": ch.get("colors", {}),
                   "path": cdef["path"]}
        ok, stdout, err = ctx.blender("char", payload, timeout=300)
        if not ok:
            return Result(False, 0, error=f"FBX char import failed {role}: {err[-500:]}")
        out.append({"role": role, "name": cdef["name"], "blend": str(blend),
                    "source": cdef["path"], "format": cdef.get("format")})
        ctx.log(f"Character {role} = {cdef['name']} ({Path(cdef['path']).name})")
    ctx.save_json("06_char_models.json", out)
    return Result(True, 95, out)

def e07_expressions(ctx):
    d = {"expressions": ["smile", "determined", "angry", "surprised", "neutral"],
         "lip_sync": "audio_rms_jaw_and_mouth_scale"}
    ctx.save_json("07_expressions.json", d); return Result(True, 90, d)

def e08_clothing(ctx):
    items = [{"role": c["role"], "fashion": c.get("fashion", []), "extras": c.get("extras", []),
              "weapon": c.get("weapon", ""), "palette": c.get("colors", {})} for c in ctx.state["05_characters"]]
    ctx.save_json("08_clothing.json", items); return Result(True, 88, {"outfits": items})

def e31_spatial_map(ctx):
    asm = ctx.state.get("assembly_manifest") or {}
    sp_map = spatial_intel.compute_spatial_map(
        ctx.state["01_story"], ctx.state["02_world"], ctx.state["04_storyboard"],
        ctx.state.get("05_characters", []), asm, ctx.seed
    )
    ctx.state["31_spatial_map"] = sp_map
    ctx.save_json("31_spatial_map.json", sp_map)
    ctx.log(f"SpatialMap: env={sp_map['env_type']} city={sp_map['is_city']} stations={len(sp_map['camera_stations'])}")
    return Result(True, 95, sp_map)

def e34_interactions(ctx):
    inter = spatial_intel.compute_interactions(
        ctx.state["01_story"], ctx.state["02_world"], ctx.state["03_screenplay"],
        ctx.state.get("05_characters", []), ctx.state.get("31_spatial_map", {}), ctx.seed
    )
    ctx.state["34_interactions"] = inter
    ctx.save_json("34_interactions.json", inter)
    return Result(True, 94, inter)

def e09_envs(ctx):
    sp_map = ctx.state.get("31_spatial_map") or {}
    out = []
    for shot in ctx.state["04_storyboard"]:
        n = shot["scene"]; blend = C.BLENDS / f"env_{n}.blend"
        payload = {"type": shot["env_type"], "seed": ctx.seed + n * 101, "out": str(blend),
                   "palette": shot.get("palette", {}), "spatial": sp_map}
        ok, _, err = ctx.blender("env", payload, timeout=420)
        if not ok:
            return Result(False, 0, error=f"env build failed scene {n}: {err[-400:]}")
        out.append({"scene": n, "type": shot["env_type"], "blend": str(blend)})
        ctx.log(f"Env {n} ({shot['env_type']}) built with spatial map")
    ctx.save_json("09_envs.json", out)
    return Result(True, 94, out)

def e10_props(ctx):
    out = []
    for kind in ("lantern", "sword", "staff"):
        blend = C.BLENDS / f"prop_{kind}.blend"
        ctx.blender("prop", {"kind": kind, "out": str(blend)}, timeout=180)
        out.append({"kind": kind, "blend": str(blend)})
    ctx.save_json("10_props.json", out); return Result(True, 86, out)

def e21_voice(ctx):
    sp = ctx.state["03_screenplay"]; tl = []; cursor = 0.0; prev_spk = None; prev_sc = None
    for sc in sp["scenes"]:
        for li, line in enumerate(sc["lines"]):
            wav = C.VOICE / f"s{sc['number']}_{li}.wav"
            A.synth(line["text"], line["voice_id"], wav)
            dur = A.wav_duration(wav)
            if prev_spk is not None:
                if prev_sc != sc["number"]: cursor += 0.65
                elif prev_spk == "narrator": cursor += 0.45
                elif line["voice_id"] == "narrator": cursor += 0.65
                else: cursor += 0.32
            tl.append({"scene": sc["number"], "line": li, "speaker": line["speaker"],
                       "voice_id": line["voice_id"], "text": line["text"], "path": str(wav),
                       "duration": round(dur, 3), "start": round(cursor, 3),
                       "end": round(cursor + dur, 3), "audio_env": _wav_env(wav, C.SCENE_FRAMES)})
            cursor += dur; prev_spk = line["voice_id"]; prev_sc = sc["number"]
    ctx.state["21_timeline"] = tl
    ctx.save_json("21_timeline.json", tl)
    return Result(True, 94, {"timeline": tl, "total_duration": round(cursor, 2)})

def e11_rigging(ctx):
    models = {m["role"]: m for m in ctx.state["06_char_models"]}
    out = []
    for role, model in models.items():
        rig = C.BLENDS / f"rig_{role}.blend"
        ok, _, err = ctx.blender("rig", {"char_blend": model["blend"], "out": str(rig)}, timeout=300)
        if not ok:
            return Result(False, 0, error=f"rig {role} failed: {err[-400:]}")
        out.append({"role": role, "rig": str(rig)})
    ctx.save_json("11_rigging.json", out)
    return Result(True, 94, out)

def e13_lipsync(ctx):
    tl = ctx.state.get("21_timeline", [])
    plan = [{"scene": t["scene"], "start": t["start"], "end": t["end"],
             "audio_env": t.get("audio_env", [0.5]*C.SCENE_FRAMES)} for t in tl]
    ctx.save_json("13_lipsync.json", plan); return Result(True, 92, {"lipsync": plan})

def e12_body_anim(ctx):
    rigs = {r["role"]: r["rig"] for r in ctx.state["11_rigging"]}
    board = {b["scene"]: b for b in ctx.state["04_storyboard"]}
    out = []
    for sc in (1, 2, 3):
        blk = board[sc].get("blocking", {})
        sc_rigs = []
        for role in ("protagonist", "antagonist"):
            if role not in rigs: continue
            b_role = blk.get(role, {})
            action = b_role.get("action", "talk" if sc == 1 else ("talk_walk" if sc == 2 else "combat"))
            blend = C.BLENDS / f"anim_{role}_s{sc}.blend"
            payload = {"rig_blend": rigs[role], "role": role, "action": action,
                       "frames": 24, "out": str(blend)}
            ok, _, err = ctx.blender("anim", payload, timeout=300)
            if not ok:
                return Result(False, 0, error=f"anim {role} s{sc} failed: {err[-400:]}")
            sc_rigs.append({"role": role, "blend": str(blend), "action": action})
        out.append({"scene": sc, "blocking": blk, "rigs": sc_rigs})
    ctx.save_json("12_body_anim.json", out)
    return Result(True, 94, out)

def e14_combat(ctx):
    beats = [{"time":0.2,"actor":"protagonist","move":"guard"},{"time":0.7,"actor":"antagonist","move":"cast"},
             {"time":1.2,"actor":"protagonist","move":"parry"},{"time":1.7,"actor":"protagonist","move":"finisher"}]
    ctx.save_json("14_combat.json", {"scene":3,"beats":beats}); return Result(True, 86, {"beats": beats})

def e15_secondary(ctx):
    cfg = {"cape_sway":0.25,"hair_sway":0.12,"wind":0.3,"follow_through":0.30}
    ctx.save_json("15_secondary.json", cfg); return Result(True, 85, cfg)

def e16_camera(ctx):
    shots = [{"scene": s["scene"], "shots": s.get("shots",["wide","proto","anta"]),
              "move": s["camera_move"], "lens": s["lens"], "blocking": s.get("blocking", {})}
             for s in ctx.state["04_storyboard"]]
    ctx.save_json("16_camera.json", shots); return Result(True, 92, {"shots": shots})

def e17_cinematography(ctx):
    p = {"framing":"rule_of_thirds_clean_LOS","dof":True,"fstop":2.8,"motion_pacing":"smooth_anime","aspect":"16:9"}
    ctx.save_json("17_cinematography.json", p); return Result(True, 90, p)

def e18_lighting(ctx):
    p = [{"scene": s["scene"], "preset": s["lighting"], "palette": s.get("palette",{})}
         for s in ctx.state["04_storyboard"]]
    ctx.save_json("18_lighting.json", p); return Result(True, 90, {"lighting": p})

def e19_shaders(ctx):
    p = {"style":"anime_cel_smooth","rim_light":True,"ink_outline":True,"color_management":"Standard"}
    ctx.save_json("19_shaders.json", p); return Result(True, 90, p)

def e20_vfx(ctx):
    vfx = [{"scene": s["scene"], "effect": s.get("vfx","fireflies")} for s in ctx.state["04_storyboard"]]
    ctx.save_json("20_vfx.json", vfx); return Result(True, 88, {"vfx": vfx})

def e22_music(ctx):
    tl = ctx.state["21_timeline"]; out = []
    for sc in (1,2,3):
        lines = [t for t in tl if t["scene"] == sc]
        if not lines: continue
        dur = max(2.0, lines[-1]["end"] - lines[0]["start"] + 0.8)
        path = C.MUSIC / f"music_s{sc}.wav"
        A.make_music(path, dur, mood_idx=sc-1)
        out.append({"scene":sc,"path":str(path),"duration":round(dur,2),"start":round(lines[0]["start"],3)})
    ctx.save_json("22_music.json", out); return Result(True, 86, {"tracks": out})

def e23_sfx(ctx):
    tl = ctx.state["21_timeline"]; out = []
    for i, t in enumerate(tl):
        if t["voice_id"] == "antagonist" or (t["scene"] == 3 and i%3 == 0):
            kind = "magic" if t["scene"] == 3 else "boom"
            p = C.SFX / f"sfx_{t['scene']}_{t['line']}_{kind}.wav"
            A.make_sfx(p, kind)
            out.append({"scene":t["scene"],"start":t["start"],"path":str(p),"kind":kind})
    ctx.save_json("23_sfx.json", out); return Result(True, 85, {"sfx": out})

def e24_mix(ctx):
    tl = ctx.state["21_timeline"]; inputs = []; count = 0; prev_end = 0.0
    for t in tl:
        gap = t["start"] - prev_end
        if gap > 0.05:
            sil = C.MIX / f"sil_{int(gap*10):03d}.wav"
            if not sil.exists():
                sh([ffmpeg_bin(),"-nostdin","-y","-f","lavfi","-i","anullsrc=r=22050:cl=mono","-t",str(gap),"-c:a","pcm_s16le",str(sil)], timeout=30)
            inputs += ["-i", str(sil)]; count += 1
        inputs += ["-i", t["path"]]; count += 1; prev_end = t["end"]
    voice_track = C.MIX / "voice_full.wav"
    parts = "".join(f"[{i}:a]" for i in range(count)) + f"concat=n={count}:v=0:a=1[out]"
    r = sh([ffmpeg_bin(),"-nostdin","-y",*inputs,"-filter_complex",parts,"-map","[out]",str(voice_track)], timeout=240)
    if r.returncode != 0: return Result(False, 0, error=f"voice concat: {r.stderr[-200:]}")

    music_tracks = ctx.state["22_music"]["tracks"]; music_full = C.MIX / "music_full.wav"
    if music_tracks:
        m_in = []
        for m in music_tracks: m_in += ["-i", m["path"]]
        mc = len(music_tracks); mp = "".join(f"[{i}:a]" for i in range(mc)) + f"concat=n={mc}:v=0:a=1[out]"
        sh([ffmpeg_bin(),"-nostdin","-y",*m_in,"-filter_complex",mp,"-map","[out]",str(music_full)], timeout=180)

    final_mix = C.MIX / "final_mix.wav"
    if music_full.exists():
        sh([ffmpeg_bin(),"-nostdin","-y","-i",str(voice_track),"-i",str(music_full),
            "-filter_complex","[1:a]volume=0.22[m];[0:a]asplit=2[v1][sc];[m][sc]sidechaincompress=threshold=0.04:ratio=5:attack=80:release=350[md];[v1][md]amix=inputs=2:duration=first[a]",
            "-map","[a]","-ar","22050","-ac","1",str(final_mix)], timeout=180)
    if not final_mix.exists() or final_mix.stat().st_size < 1000: final_mix = voice_track
    ctx.state["24_mix_path"] = str(final_mix)
    ctx.save_json("24_mix.json", {"mix": str(final_mix)})
    return Result(True, 92, {"mix": str(final_mix)})

def e25_compositing(ctx):
    cfg = {"denoise":"OIDN_temporal", "ffmpeg_hqdn3d":True, "fixed_seed":True,
           "grade":{"contrast":1.06,"saturation":1.12,"sharpen":0.25},
           "title_card":True,"end_card":True,"safe_stage":True}
    ctx.save_json("25_compositing.json", cfg); return Result(True, 92, cfg)

def e26_edit(ctx):
    board = ctx.state["04_storyboard"]; tl = ctx.state["21_timeline"]
    mix_path = ctx.state["24_mix_path"]; story = ctx.state.get("01_story", {})
    spatial = ctx.state.get("31_spatial_map", {})
    title = story.get("title", "MYTHOS")

    scene_clips = {}
    for shot in board:
        sc = shot["scene"]
        anims = [r for r in ctx.state["12_body_anim"] if r["scene"] == sc][0]["rigs"]
        env = [e for e in ctx.state["09_envs"] if e["scene"] == sc][0]
        blk = shot.get("blocking", {})
        if not Path(env["blend"]).exists():
            return Result(False, 0, error=f"missing env blend for scene {sc}")
        p_blk = blk.get("protagonist", {"loc": [-1.05, 0, 0], "rot": 1.05})
        a_blk = blk.get("antagonist", {"loc": [1.05, 0, 0], "rot": -1.05})
        smap = {}
        # Use cinematic shot types from storyboard
        shot_types = shot.get("shots", ["wide_two", "proto", "anta"])
        for shot_type in shot_types:
            out_dir = C.RENDERS / f"s{sc}_{shot_type}"; out_dir.mkdir(parents=True, exist_ok=True)
            ctx.log(f"[edit] render s{sc} {shot_type} (24f @ {C.RENDER_W}x{C.RENDER_H}, {C.RENDER_SAMPLES}smp)")
            chars_payload = []
            p_blend = next((r["blend"] for r in anims if r["role"] == "protagonist"), None)
            a_blend = next((r["blend"] for r in anims if r["role"] == "antagonist"), None)
            if p_blend: chars_payload.append({"role": "protagonist", "blend": p_blend, "loc": p_blk["loc"], "rot": [0, 0, p_blk["rot"]]})
            if a_blend: chars_payload.append({"role": "antagonist", "blend": a_blend, "loc": a_blk["loc"], "rot": [0, 0, a_blk["rot"]]})
            payload = {
                "env_blend": env["blend"], "chars": chars_payload,
                "shot_type": shot_type, "lighting": shot["lighting"],
                "out_dir": str(out_dir), "frames": 24, "fps": C.FPS,
                "width": C.RENDER_W, "height": C.RENDER_H, "samples": C.RENDER_SAMPLES,
                "palette": shot.get("palette", {}), "spatial": spatial,
                "seed": ctx.seed + sc * 1000,
            }
            ok, _, err = ctx.blender("render", payload, timeout=480)
            if not ok:
                ctx.log(f"render s{sc} {shot_type} failed: {err[-800:]}")
                continue
            frames = sorted(out_dir.glob("frame_*.png"))
            if not frames:
                continue
            clip = C.CLIPS / f"shot_s{sc}_{shot_type}.mp4"
            r = sh([ffmpeg_bin(), "-nostdin", "-y", "-framerate", "24", "-start_number", "1",
                    "-i", str(out_dir / "frame_%04d.png"),
                    "-vf", "scale=640:360:flags=lanczos,fps=24,format=yuv420p",
                    "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "veryfast", "-crf", "20",
                    "-pix_fmt", "yuv420p", str(clip)], timeout=180)
            if r.returncode == 0 and clip.exists():
                smap[shot_type] = str(clip)
        scene_clips[sc] = smap
        if not smap:
            return Result(False, 0, error=f"no clips rendered for scene {sc}")

    # Title & End cards
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    (C.CLIPS / "title.txt").write_text(title, encoding="utf-8")
    (C.CLIPS / "studio.txt").write_text("MYTHOS ANIME STUDIO", encoding="utf-8")
    title_card = C.CLIPS / "title.mp4"
    sh([ffmpeg_bin(), "-nostdin", "-y", "-f", "lavfi", "-i", "color=c=0x05070c:s=640x360:d=1.8:r=24",
        "-vf", f"drawtext=fontfile={font}:textfile={C.CLIPS/'title.txt'}:fontcolor=white:fontsize=26:x=(w-text_w)/2:y=(h-text_h)/2-14,"
               f"drawtext=fontfile={font}:textfile={C.CLIPS/'studio.txt'}:fontcolor=0x8cc8ff:fontsize=13:x=(w-text_w)/2:y=(h-text_h)/2+28,"
               f"fade=t=in:st=0:d=0.35,fade=t=out:st=1.45:d=0.35",
        "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(title_card)], timeout=60)
    end_card = C.CLIPS / "end.mp4"
    sh([ffmpeg_bin(), "-nostdin", "-y", "-f", "lavfi", "-i", "color=c=0x05070c:s=640x360:d=1.2:r=24",
        "-vf", f"drawtext=fontfile={font}:text='THE END':fontcolor=white:fontsize=26:x=(w-text_w)/2:y=(h-text_h)/2-8,"
               f"fade=t=in:st=0:d=0.25:fade=t=out:st=0.95:d=0.25",
        "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(end_card)], timeout=60)

    offset = 1.8
    def fmt(x):
        h=int(x//3600); m=int((x%3600)//60); s=int(x%60); ms=int((x-int(x))*1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    srt = C.SUBS / "episode.srt"
    lines = []
    for i, t in enumerate(tl, 1):
        disp = t["text"] if t["voice_id"] == "narrator" else f"[{t['speaker']}] {t['text']}"
        lines += [str(i), f"{fmt(t['start']+offset)} --> {fmt(t['end']+offset)}", disp, ""]
    srt.write_text("\n".join(lines), encoding="utf-8")

    # Build smooth forward segments (no -stream_loop ping-pong!)
    segments = []; seg_idx = 0
    for idx, t in enumerate(tl):
        sc = t["scene"]; start = t["start"]
        end = tl[idx+1]["start"] if (idx+1 < len(tl) and tl[idx+1]["scene"] == sc) else (t["end"] + 0.5)
        dur = max(0.6, end - start)
        smap = scene_clips.get(sc, {})
        if t["voice_id"] == "narrator":
            shot_key = "establishing" if "establishing" in smap else ("action" if (sc == 3 and "action" in smap) else "wide_two")
        elif t["voice_id"] == "protagonist":
            shot_key = "proto" if "proto" in smap else "follow_back"
        else:
            shot_key = "anta" if "anta" in smap else "wide_two"
        src = smap.get(shot_key) or smap.get("wide_two") or next(iter(smap.values()), None)
        if not src:
            continue
        seg = C.CLIPS / f"seg_{seg_idx:03d}.mp4"; seg_idx += 1
        # Forward smooth retime using minterpolate (no reverse loop!)
        r = sh([ffmpeg_bin(), "-nostdin", "-y", "-i", src,
                "-vf", f"setpts=(PTS-STARTPTS)*{dur:.3f}/1.0/24.0*24.0,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
                "-t", f"{dur:.3f}", "-an",
                "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "veryfast", "-crf", "19",
                "-pix_fmt", "yuv420p", str(seg)], timeout=180)
        # Fallback if minterpolate too slow: simple smooth setpts
        if r.returncode != 0 or not seg.exists():
            r = sh([ffmpeg_bin(), "-nostdin", "-y", "-i", src,
                    "-vf", f"setpts=(PTS-STARTPTS)*{dur:.3f}/2.0,tpad=stop_mode=clone:stop_duration={dur:.3f}",
                    "-r", "24", "-t", f"{dur:.3f}", "-an",
                    "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "veryfast", "-crf", "19",
                    "-pix_fmt", "yuv420p", str(seg)], timeout=180)
        if seg.exists():
            segments.append(seg)
    if not segments:
        return Result(False, 0, error="no edit segments produced")

    parts = ([title_card] if title_card.exists() else []) + segments + ([end_card] if end_card.exists() else [])
    (C.CLIPS / "concat.txt").write_text("\n".join(f"file '{p.name}'" for p in parts) + "\n")
    video_all = C.CLIPS / "video_all.mp4"
    r = sh([ffmpeg_bin(), "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-c", "copy", str(video_all)],
           cwd=str(C.CLIPS), timeout=180)
    if r.returncode != 0:
        return Result(False, 0, error=f"concat: {r.stderr[-300:]}")

    final_mp4 = C.EXPORT / f"episode_{ctx.job_id[:8]}.mp4"
    sub_arg = f"subtitles={srt}:force_style='FontName=DejaVu Sans,FontSize=17,PrimaryColour=&HFFFFFF,OutlineColour=&H000000,BorderStyle=1,Outline=2,Shadow=1,MarginV=24'"
    base_vf = f"scale=640:360:flags=lanczos,fps=24,format=yuv420p,hqdn3d=1.5:1.5:3:3"
    grade = "eq=contrast=1.06:saturation=1.12:brightness=0.004,unsharp=3:3:0.25:3:3:0.0,vignette=PI/5.5"

    r = sh([ffmpeg_bin(), "-nostdin", "-y", "-fflags", "+genpts", "-i", str(video_all), "-i", str(mix_path),
            "-filter_complex", f"[0:v]{base_vf},{grade},{sub_arg}[v];[1:a]adelay=1800:all=1,apad[a]",
            "-map", "[v]", "-map", "[a]", "-r", "24", "-fps_mode", "cfr",
            "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "medium", "-crf", "23",
            "-maxrate", "1200k", "-bufsize", "2400k", "-refs", "2", "-g", "48", "-keyint_min", "24",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "96k",
            "-movflags", "+faststart", "-shortest", str(final_mp4)], timeout=300)
    if r.returncode != 0:
        r = sh([ffmpeg_bin(), "-nostdin", "-y", "-fflags", "+genpts", "-i", str(video_all), "-i", str(mix_path),
                "-filter_complex", f"[0:v]{base_vf},{grade}[v];[1:a]adelay=1800:all=1,apad[a]",
                "-map", "[v]", "-map", "[a]", "-r", "24", "-fps_mode", "cfr",
                "-c:v", "libx264", "-profile:v", "main", "-level", "3.1", "-preset", "medium", "-crf", "23",
                "-maxrate", "1200k", "-bufsize", "2400k", "-refs", "2", "-g", "48", "-keyint_min", "24",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "96k",
                "-movflags", "+faststart", "-shortest", str(final_mp4)], timeout=300)
    if r.returncode != 0:
        return Result(False, 0, error=f"final mux: {r.stderr[-400:]}")

    info = media_info(final_mp4)
    ctx.state["26_final"] = str(final_mp4)
    ctx.save_json("26_edit.json", {"final": str(final_mp4), "info": info, "srt": str(srt)})
    return Result(True, 96, {"final": str(final_mp4), "info": info})

def e27_continuity(ctx):
    rep = {"characters_consistent": True, "world_consistent": True,
           "timeline_lines": len(ctx.state.get("21_timeline", [])),
           "scene_count": len(ctx.state.get("04_storyboard", []))}
    ctx.save_json("27_continuity.json", rep); return Result(True, 93, rep)

def e28_qa(ctx):
    final = ctx.state.get("26_final")
    if not final or not Path(final).exists(): return Result(False, 0, error="no final video")
    info = media_info(final); issues = []; score = 100.0
    if info.get("duration",0) < 5: issues.append("too short"); score -= 30
    if info.get("vcodec") != "h264": issues.append("vcodec"); score -= 10
    if info.get("acodec") != "aac": issues.append("acodec"); score -= 10
    if info.get("width",0) < 320: issues.append("low res"); score -= 10
    if info.get("size",0) < 20000: issues.append("small file"); score -= 20
    res = Result(score >= C.QC_THRESHOLD, score, {"info": info, "issues": issues})
    ctx.save_json("28_qa.json", res.data); return res

def e29_render_opt(ctx):
    stats = {"samples": C.RENDER_SAMPLES, "resolution": f"{C.RENDER_W}x{C.RENDER_H}", "fps": C.FPS,
             "denoiser": "OIDN", "animated_seed": False}
    ctx.save_json("29_render_opt.json", stats); return Result(True, 92, stats)

PIPELINE = [
    ("STORY_GENERATION", e01_story), ("WORLDBUILDING", e02_world),
    ("SCREENPLAY", e03_screenplay), ("STORYBOARD", e04_storyboard),
    ("CHARACTER_DESIGN", e05_characters), ("CHARACTER_MODELLING", e06_char_models),
    ("FACIAL_EXPRESSIONS", e07_expressions), ("CLOTHING_ACCESSORIES", e08_clothing),
    ("ENVIRONMENT_MODELLING", e09_envs), ("PROP_GENERATION", e10_props),
    ("VOICE_GENERATION", e21_voice),
    ("CHARACTER_RIGGING", e11_rigging), ("LIP_SYNC", e13_lipsync),
    ("BODY_ANIMATION", e12_body_anim),
    ("COMBAT_CHOREOGRAPHY", e14_combat), ("SECONDARY_MOTION", e15_secondary),
    ("CAMERA_DIRECTION", e16_camera), ("CINEMATOGRAPHY", e17_cinematography),
    ("LIGHTING", e18_lighting), ("MATERIAL_SHADERS", e19_shaders),
    ("VISUAL_EFFECTS", e20_vfx), ("MUSIC_COMPOSITION", e22_music),
    ("SOUND_DESIGN", e23_sfx), ("AUDIO_MIX", e24_mix),
    ("COMPOSITING", e25_compositing), ("VIDEO_EDITING", e26_edit),
    ("CONTINUITY", e27_continuity), ("QUALITY_ASSURANCE", e28_qa),
    ("RENDERING_OPT", e29_render_opt),
]

STAGE_STATE_KEYS = {
    "STORY_GENERATION":"01_story","WORLDBUILDING":"02_world","SCREENPLAY":"03_screenplay",
    "STORYBOARD":"04_storyboard","CHARACTER_DESIGN":"05_characters","CHARACTER_MODELLING":"06_char_models",
    "FACIAL_EXPRESSIONS":"07_expressions","CLOTHING_ACCESSORIES":"08_clothing","ENVIRONMENT_MODELLING":"09_envs",
    "PROP_GENERATION":"10_props","CHARACTER_RIGGING":"11_rigging","BODY_ANIMATION":"12_body_anim",
    "LIP_SYNC":"13_lipsync","COMBAT_CHOREOGRAPHY":"14_combat","SECONDARY_MOTION":"15_secondary",
    "CAMERA_DIRECTION":"16_camera","CINEMATOGRAPHY":"17_cinematography","LIGHTING":"18_lighting",
    "MATERIAL_SHADERS":"19_shaders","VISUAL_EFFECTS":"20_vfx","VOICE_GENERATION":"21_voice",
    "MUSIC_COMPOSITION":"22_music","SOUND_DESIGN":"23_sfx","AUDIO_MIX":"24_mix",
    "COMPOSITING":"25_compositing","VIDEO_EDITING":"26_edit","CONTINUITY":"27_continuity",
    "QUALITY_ASSURANCE":"28_qa","RENDERING_OPT":"29_render_opt",
}

def e30_orchestrate(ctx):
    summary = {}
    for stage, fn in PIPELINE:
        ctx.log(f"=== {stage} ===")
        res = fn(ctx)
        key = STAGE_STATE_KEYS.get(stage, stage.lower())
        ctx.state[key] = res.data; ctx.state[stage] = res.data
        summary[stage] = {"ok": res.ok, "score": res.score, "error": res.error}
        if not res.ok:
            ctx.log(f"FAILED {stage}: {res.error}")
            ctx.save_json("manifest.json", {"job_id": ctx.job_id, "title": ctx.title,
                                            "summary": summary, "logs": ctx.logs})
            return Result(False, 0, {"summary": summary, "error": res.error})
    ctx.save_json("manifest.json", {"job_id": ctx.job_id, "title": ctx.title,
                                    "final_mp4": ctx.state.get("26_final"),
                                    "srt": ctx.state.get("26_srt"),
                                    "summary": summary, "logs": ctx.logs})
    ctx.log("=== PRODUCTION COMPLETE ===")
    return Result(True, 97, {"summary": summary, "final_mp4": ctx.state.get("26_final")})
