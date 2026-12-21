#!/usr/bin/env python3
"""
THE BUNKER LOG — V2 Studio Render Engine (1:1 The Shelter Log Pipeline)
Author: AACE
- 54 crisp flat-2D hand-drawn shots (~9-10 min, ~10s/shot)
- Real Mixkit dark ominous orchestral film score + real blizzard/fire/door/elec/horror SFX (ZERO sine waves!)
- Real edge-tts documentary voiceover (en-US-ChristopherNeural) with sidechain ducking & -14 LUFS mastering
- Exact The Shelter Log top-left archival date stamp + crisp bottom-center pill captions
- Outputs:
    1) ep01_v2_shelter_log_16x9_1080p.mp4   (Full 54-shot 1080p YouTube episode)
    2) ep01_v2_pilot_65s_16x9.mp4           (65-second Act 1 preview pilot)
    3) ep01_v2_vertical_9x16_80s.mp4        (80+ second 9:16 TikTok Creator Rewards vertical cut)
"""

import os
import re
import sys
import json
import math
import time
import random
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageDraw, ImageFont

BASE = "/Users/wu/.gemini/antigravity/scratch/the-bunker-log/v2_shelter_log"
SCENES_DIR = f"{BASE}/scenes"
AUDIO_LIB = "/Users/wu/.gemini/antigravity/scratch/the-bunker-log/v2_audio_lib"
TTS_DIR = f"{BASE}/tts_cache"
WORK_DIR = f"{BASE}/work"
CLIPS_DIR = f"{WORK_DIR}/clips"
BADGES_DIR = f"{WORK_DIR}/badges"
ENV_DIR = f"{WORK_DIR}/env"

for d in (TTS_DIR, WORK_DIR, CLIPS_DIR, BADGES_DIR, ENV_DIR):
    os.makedirs(d, exist_ok=True)

FFMPEG = shutil.which("ffmpeg") or "/Users/wu/.local/bin/ffmpeg"
FPS = 24
PRE_PAD = 0.25
POST_PAD = 0.40


def run_cmd(cmd, check=True):
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if check and res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd[:10])}\n{res.stderr[-1200:]}")
    return res


def probe_duration(path):
    res = subprocess.run([FFMPEG, "-i", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", res.stderr)
    if not m:
        raise RuntimeError(f"Could not probe duration of {path}: {res.stderr[-400:]}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def load_font(size, bold=True):
    candidates = [
        ("/System/Library/Fonts/HelveticaNeue.ttc", 1 if bold else 0),
        ("/System/Library/Fonts/Helvetica.ttc", 1 if bold else 0),
        ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 0),
    ]
    for fp, idx in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(fp, size)
                except Exception:
                    pass
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# STEP 1: TTS SYNTHESIS (with retries & SRT capture)
# ---------------------------------------------------------------------------
def synth_one_shot(shot, voice, rate, pitch):
    sid = shot["id"]
    mp3 = f"{TTS_DIR}/shot_{sid:02d}.mp3"
    srt = f"{TTS_DIR}/shot_{sid:02d}.srt"
    txt_file = f"{TTS_DIR}/shot_{sid:02d}.txt"

    # Cache hit check (also invalidate if text changed)
    text = shot["text"].strip()
    if os.path.exists(mp3) and os.path.getsize(mp3) > 2000 and os.path.exists(txt_file):
        with open(txt_file, "r", encoding="utf-8") as f:
            if f.read().strip() == text:
                return sid, probe_duration(mp3)

    for attempt in range(1, 6):
        try:
            cmd = [
                sys.executable, "-m", "edge_tts",
                "--voice", voice,
                f"--rate={rate}",
                f"--pitch={pitch}",
                "--text", text,
                "--write-media", mp3,
                "--write-subtitles", srt,
            ]
            run_cmd(cmd, check=True)
            if os.path.exists(mp3) and os.path.getsize(mp3) > 2000:
                with open(txt_file, "w", encoding="utf-8") as f:
                    f.write(text)
                return sid, probe_duration(mp3)
        except Exception as e:
            print(f"[TTS retry {attempt}/5] shot {sid:02d}: {e}")
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"TTS failed permanently on shot {sid:02d}")


def parse_srt_time(s):
    h, m, rest = s.strip().split(":")
    sec, ms = rest.replace(".", ",").split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000.0


def chunk_text_clean(text, max_words=6, max_chars=36):
    words = text.split()
    chunks, cur = [], []
    for w in words:
        cand = " ".join(cur + [w])
        if cur and (len(cur) >= max_words or len(cand) > max_chars):
            chunks.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
            if w.endswith((".", "!", "?", "—", ":")) and len(cur) >= 3:
                chunks.append(" ".join(cur))
                cur = []
    if cur:
        if len(cur) <= 2 and chunks and len(chunks[-1]) + len(" ".join(cur)) < 44:
            chunks[-1] = chunks[-1] + " " + " ".join(cur)
        else:
            chunks.append(" ".join(cur))
    return chunks


def get_shot_caption_events(shot, start_t, tts_dur):
    """Return list of (abs_start, abs_end, caption_text) tightly synced to speech."""
    sid = shot["id"]
    srt = f"{TTS_DIR}/shot_{sid:02d}.srt"
    raw_cues = []
    if os.path.exists(srt):
        with open(srt, "r", encoding="utf-8", errors="ignore") as f:
            blocks = re.split(r"\n\s*\n", f.read().strip())
        for b in blocks:
            lines = [ln.strip() for ln in b.splitlines() if ln.strip()]
            if len(lines) >= 3 and "-->" in lines[1]:
                t0s, t1s = lines[1].split("-->")
                t0, t1 = parse_srt_time(t0s), parse_srt_time(t1s)
                txt = " ".join(lines[2:]).strip()
                if txt:
                    raw_cues.append((t0, t1, txt))

    if not raw_cues:
        raw_cues = [(0.0, tts_dur, shot["text"].strip())]

    events = []
    for t0, t1, txt in raw_cues:
        chunks = chunk_text_clean(txt, max_words=6, max_chars=36)
        total_chars = max(1, sum(len(c) for c in chunks))
        span = max(0.25, t1 - t0)
        cur_t = t0
        for c in chunks:
            d = span * (len(c) / total_chars)
            events.append((start_t + PRE_PAD + cur_t, start_t + PRE_PAD + cur_t + d, c))
            cur_t += d
    return events


def fmt_ass_time(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_ass_file(events, out_path, res_x=1920, res_y=1080, font_size=46, margin_v=58):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {res_x}
PlayResY: {res_y}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ShelterCap,Helvetica Neue,{font_size},&H00FFFFFF,&H00FFFFFF,&H3812161C,&H3812161C,-1,0,0,0,100,100,0.4,0,3,13,0,2,80,80,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for s, e, txt in events:
        clean = txt.replace("\\", "").replace("{", "").replace("}", "")
        lines.append(f"Dialogue: 0,{fmt_ass_time(s)},{fmt_ass_time(e)},ShelterCap,,0,0,0,,{clean}\n")
    with open(out_path, "w", encoding="utf-8") as f:
        f.writelines(lines)


# ---------------------------------------------------------------------------
# STEP 2: TOP-LEFT ARCHIVAL BADGE + DRIFTING CARTOON SNOW OVERLAYS
# ---------------------------------------------------------------------------
def build_badge_png(shot, out_path):
    img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    f_top = load_font(38, bold=True)
    f_sub = load_font(22, bold=False)

    top_txt = shot["stamp_top"]
    sub_txt = shot["stamp_sub"]

    b1 = draw.textbbox((0, 0), top_txt, font=f_top)
    b2 = draw.textbbox((0, 0), sub_txt, font=f_sub)
    w1, h1 = b1[2] - b1[0], b1[3] - b1[1]
    w2, h2 = b2[2] - b2[0], b2[3] - b2[1]

    pad_x, pad_y = 26, 18
    box_w = max(w1, w2) + pad_x * 2
    box_h = h1 + h2 + 14 + pad_y * 2
    x0, y0 = 44, 38

    draw.rounded_rectangle(
        [x0, y0, x0 + box_w, y0 + box_h],
        radius=10,
        fill=(24, 29, 36, 182),
    )
    draw.text((x0 + pad_x - b1[0], y0 + pad_y - b1[1]), top_txt, font=f_top, fill=(255, 255, 255, 252))
    draw.text((x0 + pad_x - b2[0], y0 + pad_y + h1 + 14 - b2[1]), sub_txt, font=f_sub, fill=(224, 232, 240, 238))
    img.save(out_path)


def build_snow_loop(out_mov, count, wind_x, fall_y, seed):
    if os.path.exists(out_mov) and os.path.getsize(out_mov) > 50000:
        return
    rng = random.Random(seed)
    n_frames = FPS * 5  # seamless 5-second tile loop (120 frames)
    flakes = []
    for _ in range(count):
        # Integer cycles per 5s so x(0)==x(n_frames) and y(0)==y(n_frames) seamlessly!
        cx = rng.choice([1, 2]) if wind_x > 0 else 1
        cy = rng.choice([1, 2])
        flakes.append({
            "x0": rng.uniform(0, 1920),
            "y0": rng.uniform(0, 1080),
            "vx": (1920 * cx) / n_frames * (1 if wind_x >= 0 else -1),
            "vy": (1080 * cy) / n_frames,
            "r": rng.uniform(2.0, 5.2 if count > 100 else 3.8),
            "alpha": rng.randint(130, 225),
            "streak": wind_x > 180,
        })

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgba", "-s", "1920x1080", "-r", str(FPS),
        "-i", "-",
        "-c:v", "qtrle", "-pix_fmt", "argb",
        out_mov,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for fidx in range(n_frames):
        im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for fl in flakes:
            x = (fl["x0"] + fl["vx"] * fidx) % 1920
            y = (fl["y0"] + fl["vy"] * fidx) % 1080
            r = fl["r"]
            col = (248, 252, 255, fl["alpha"])
            if fl["streak"]:
                d.line([(x, y), (x - r * 3.2, y - r * 1.1)], fill=col, width=max(2, int(r * 0.9)))
            else:
                d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    err = proc.stderr.read()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"Snow overlay failed: {err.decode()[-600:]}")


# ---------------------------------------------------------------------------
# STEP 3: PER-SHOT 24FPS VIDEO RENDERING
# ---------------------------------------------------------------------------
def render_one_shot(shot, dur, is_first, is_last, snow_heavy, snow_light):
    sid = shot["id"]
    img_path = f"{SCENES_DIR}/shot_{sid:02d}.jpg"
    badge_path = f"{BADGES_DIR}/badge_{sid:02d}.png"
    out_mp4 = f"{CLIPS_DIR}/clip_{sid:02d}.mp4"
    if os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 200000:
        try:
            if probe_duration(out_mp4) >= dur - 0.4:
                return sid, out_mp4
        except Exception:
            pass

    build_badge_png(shot, badge_path)

    n_frames = max(24, int(round(dur * FPS)))
    motion = shot.get("motion", "zoom_in")
    # Smooth 2160x1215 oversampled Ken Burns motion (fast, sharp, zero jitter!)
    if motion == "zoom_in":
        zp = f"zoompan=z='1.0+0.055*on/{n_frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n_frames}:s=1920x1080:fps={FPS}"
    elif motion == "zoom_out":
        zp = f"zoompan=z='1.055-0.055*on/{n_frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n_frames}:s=1920x1080:fps={FPS}"
    elif motion == "pan_right":
        zp = f"zoompan=z='1.06':x='(iw-iw/zoom)*on/{n_frames}':y='ih/2-(ih/zoom/2)':d={n_frames}:s=1920x1080:fps={FPS}"
    else:  # pan_left
        zp = f"zoompan=z='1.06':x='(iw-iw/zoom)*(1-on/{n_frames})':y='ih/2-(ih/zoom/2)':d={n_frames}:s=1920x1080:fps={FPS}"

    fx = shot.get("fx", "none")
    inputs = ["-i", img_path, "-i", badge_path]
    filter_parts = [f"[0:v]scale=2160:1215:force_original_aspect_ratio=increase,crop=2160:1215,{zp},format=yuv420p[base]"]
    cur = "[base]"

    if fx == "cold_vignette":
        filter_parts.append(f"{cur}vignette=PI/5.2[v1]")
        cur = "[v1]"
    elif fx in ("fire_glow", "lamp_glow"):
        filter_parts.append(f"{cur}eq=saturation=1.04:gamma_r=1.025:gamma_b=0.97,vignette=PI/6.5[v1]")
        cur = "[v1]"

    if fx in ("snow_heavy", "snow_light"):
        snow_file = snow_heavy if fx == "snow_heavy" else snow_light
        inputs.extend(["-stream_loop", "-1", "-i", snow_file])
        filter_parts.append(f"{cur}[2:v]overlay=0:0:shortest=1[vsnow]")
        cur = "[vsnow]"

    # CRITICAL: badge PNG is 1 frame -> use eof_action=repeat (NEVER shortest=1!)
    filter_parts.append(f"{cur}[1:v]overlay=0:0:eof_action=repeat[vbadged]")
    cur = "[vbadged]"

    fades = []
    if is_first:
        fades.append("fade=t=in:st=0:d=0.6")
    if is_last:
        fades.append(f"fade=t=out:st={max(0.1, dur - 1.4):.3f}:d=1.4")
    if fades:
        filter_parts.append(f"{cur}{','.join(fades)}[vout]")
        cur = "[vout]"

    cmd = [
        FFMPEG, "-y",
        *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", cur,
        "-t", f"{dur:.4f}",
        "-r", str(FPS),
        "-c:v", "h264_videotoolbox", "-b:v", "2800k",
        "-pix_fmt", "yuv420p",
        "-an",
        out_mp4,
    ]
    run_cmd(cmd, check=True)
    actual_d = probe_duration(out_mp4)
    if actual_d < dur - 0.5:
        raise RuntimeError(f"Shot {sid:02d} truncated! expected {dur:.2f}s, got {actual_d:.2f}s")
    return sid, out_mp4


# ---------------------------------------------------------------------------
# STEP 4: REAL STUDIO MIXKIT AUDIO MASTERING (ZERO PYTHON SINE WAVES!)
# ---------------------------------------------------------------------------
def build_master_audio(shots, timeline, total_dur, out_m4a):
    # 4A. Assemble continuous processed Voiceover WAV (48kHz stereo)
    voice_wav = f"{WORK_DIR}/stem_voice.wav"
    v_inputs = []
    v_filters = []
    for idx, (shot, info) in enumerate(zip(shots, timeline)):
        mp3 = f"{TTS_DIR}/shot_{shot['id']:02d}.mp3"
        v_inputs.extend(["-i", mp3])
        delay_ms = int(round((info["start"] + PRE_PAD) * 1000))
        v_filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={delay_ms}|{delay_ms}[v{idx}]")

    mix_tags = "".join(f"[v{i}]" for i in range(len(shots)))
    v_filters.append(
        f"{mix_tags}amix=inputs={len(shots)}:normalize=0:dropout_transition=0,"
        f"highpass=f=85,equalizer=f=2800:width_type=o:width=1.2:g=2.2,"
        f"acompressor=threshold=-18dB:ratio=2.6:attack=10:release=110:makeup=2.0,"
        f"apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}[vout]"
    )
    run_cmd([FFMPEG, "-y", *v_inputs, "-filter_complex", ";".join(v_filters), "-map", "[vout]", "-ar", "48000", "-ac", "2", voice_wav])

    # 4B. Real Mixkit Ominous Orchestral Film Score (crossfading across >16 min cleanly!)
    score_wav = f"{WORK_DIR}/stem_score.wav"
    bgm_files = [
        f"{AUDIO_LIB}/bgm_ominous_01.mp3",
        f"{AUDIO_LIB}/bgm_ominous_02.mp3",
        f"{AUDIO_LIB}/bgm_ominous_03.mp3",
        f"{AUDIO_LIB}/bgm_ominous_04.mp3",
        f"{AUDIO_LIB}/bgm_ominous_01.mp3",
        f"{AUDIO_LIB}/bgm_ominous_02.mp3",
        f"{AUDIO_LIB}/bgm_ominous_03.mp3",
    ]
    b_in = []
    for bf in bgm_files:
        b_in.extend(["-i", bf])
    b_fc = (
        "[0:a]aresample=48000,aformat=channel_layouts=stereo[b0];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo[b1];"
        "[2:a]aresample=48000,aformat=channel_layouts=stereo[b2];"
        "[3:a]aresample=48000,aformat=channel_layouts=stereo[b3];"
        "[4:a]aresample=48000,aformat=channel_layouts=stereo[b4];"
        "[5:a]aresample=48000,aformat=channel_layouts=stereo[b5];"
        "[6:a]aresample=48000,aformat=channel_layouts=stereo[b6];"
        "[b0][b1]acrossfade=d=3.5:c1=tri:c2=tri[x01];"
        "[x01][b2]acrossfade=d=3.5:c1=tri:c2=tri[x02];"
        "[x02][b3]acrossfade=d=3.5:c1=tri:c2=tri[x03];"
        "[x03][b4]acrossfade=d=3.5:c1=tri:c2=tri[x04];"
        "[x04][b5]acrossfade=d=3.5:c1=tri:c2=tri[x05];"
        "[x05][b6]acrossfade=d=3.5:c1=tri:c2=tri[x06];"
        f"[x06]atrim=0:{total_dur:.3f},afade=t=in:st=0:d=2.2,"
        f"afade=t=out:st={max(0.5, total_dur - 3.2):.3f}:d=3.2,"
        f"volume=-14.5dB[bout]"
    )
    run_cmd([FFMPEG, "-y", *b_in, "-filter_complex", b_fc, "-map", "[bout]", "-ar", "48000", "-ac", "2", score_wav])

    # 4C. Real Mixkit Dynamic Environment Bed per shot (blizzard / wind / crackling stove / muffled storm)
    env_wav = f"{WORK_DIR}/stem_env.wav"
    env_segs = []
    wind_loop = f"{AUDIO_LIB}/sfx_wind_03.mp3"
    fire_loop = f"{AUDIO_LIB}/sfx_fire_01.mp3"
    for shot, info in zip(shots, timeline):
        sid = shot["id"]
        env_type = shot.get("env", "wind_light")
        d = info["dur"]
        seg = f"{ENV_DIR}/env_{sid:02d}.wav"
        fade_out_st = max(0.05, d - 0.20)
        if env_type == "blizzard":
            run_cmd([
                FFMPEG, "-y", "-stream_loop", "-1", "-i", wind_loop,
                "-t", f"{d:.4f}",
                "-af", f"aresample=48000,aformat=channel_layouts=stereo,highpass=f=90,lowpass=f=3200,volume=-19dB,afade=t=in:st=0:d=0.20,afade=t=out:st={fade_out_st:.4f}:d=0.20",
                seg,
            ])
        elif env_type == "wind_light":
            run_cmd([
                FFMPEG, "-y", "-stream_loop", "-1", "-i", wind_loop,
                "-t", f"{d:.4f}",
                "-af", f"aresample=48000,aformat=channel_layouts=stereo,highpass=f=120,lowpass=f=1400,volume=-27dB,afade=t=in:st=0:d=0.20,afade=t=out:st={fade_out_st:.4f}:d=0.20",
                seg,
            ])
        elif env_type == "indoor_fire":
            run_cmd([
                FFMPEG, "-y", "-stream_loop", "-1", "-i", fire_loop,
                "-t", f"{d:.4f}",
                "-af", f"aresample=48000,aformat=channel_layouts=stereo,highpass=f=100,volume=-18.5dB,afade=t=in:st=0:d=0.20,afade=t=out:st={fade_out_st:.4f}:d=0.20",
                seg,
            ])
        elif env_type in ("indoor_cold", "quiet_night"):
            run_cmd([
                FFMPEG, "-y", "-stream_loop", "-1", "-i", wind_loop,
                "-t", f"{d:.4f}",
                "-af", f"aresample=48000,aformat=channel_layouts=stereo,lowpass=f=480,volume=-28dB,afade=t=in:st=0:d=0.20,afade=t=out:st={fade_out_st:.4f}:d=0.20",
                seg,
            ])
        else:  # dawn_calm
            run_cmd([
                FFMPEG, "-y", "-stream_loop", "-1", "-i", wind_loop,
                "-t", f"{d:.4f}",
                "-af", f"aresample=48000,aformat=channel_layouts=stereo,lowpass=f=900,volume=-33dB,afade=t=in:st=0:d=0.20,afade=t=out:st={fade_out_st:.4f}:d=0.20",
                seg,
            ])
        env_segs.append(seg)

    env_list = f"{WORK_DIR}/env_concat.txt"
    with open(env_list, "w") as f:
        for seg in env_segs:
            f.write(f"file '{seg}'\n")
    run_cmd([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", env_list, "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", env_wav])

    # 4D. Real Mixkit Scene-Synced Sound Effects Stem
    sfx_wav = f"{WORK_DIR}/stem_sfx.wav"
    sfx_events = []
    for shot, info in zip(shots, timeline):
        sfx_name = shot.get("sfx")
        if sfx_name:
            sf_path = f"{AUDIO_LIB}/sfx_{sfx_name}.mp3"
            if os.path.exists(sf_path):
                vol = "-12dB"
                if sfx_name.startswith("horror"):
                    vol = "-15.5dB"
                elif sfx_name.startswith("door_03"):
                    vol = "-8.5dB"   # crisp 3 knocks!
                elif sfx_name.startswith("elec"):
                    vol = "-11dB"
                elif sfx_name.startswith("snow"):
                    vol = "-15dB"
                elif sfx_name.startswith("wind"):
                    vol = "-17dB"
                sfx_events.append((sf_path, info["start"] + 0.12, min(info["dur"] - 0.15, 7.5), vol))

    if sfx_events:
        s_in = []
        s_fc = []
        for idx, (sf_path, st, max_d, vol) in enumerate(sfx_events):
            s_in.extend(["-i", sf_path])
            delay_ms = int(round(st * 1000))
            fade_st = max(0.05, max_d - 0.35)
            s_fc.append(
                f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
                f"atrim=0:{max_d:.3f},afade=t=out:st={fade_st:.3f}:d=0.35,"
                f"volume={vol},adelay={delay_ms}|{delay_ms}[s{idx}]"
            )
        stags = "".join(f"[s{i}]" for i in range(len(sfx_events)))
        s_fc.append(f"{stags}amix=inputs={len(sfx_events)}:normalize=0:dropout_transition=0,apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}[sout]")
        run_cmd([FFMPEG, "-y", *s_in, "-filter_complex", ";".join(s_fc), "-map", "[sout]", "-ar", "48000", "-ac", "2", sfx_wav])
    else:
        run_cmd([FFMPEG, "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", f"{total_dur:.3f}", sfx_wav])

    # 4E. Final Broadcast Mix with Real Sidechain Ducking + -14 LUFS Loudness
    mix_fc = (
        "[0:a]asplit=2[v_main][v_sc];"
        "[1:a][v_sc]sidechaincompress=threshold=0.025:ratio=4.5:attack=35:release=420:makeup=1[score_ducked];"
        "[v_main][score_ducked][2:a][3:a]amix=inputs=4:normalize=0:dropout_transition=0,"
        "loudnorm=I=-14:TP=-1.2:LRA=11[aout]"
    )
    run_cmd([
        FFMPEG, "-y",
        "-i", voice_wav,
        "-i", score_wav,
        "-i", env_wav,
        "-i", sfx_wav,
        "-filter_complex", mix_fc,
        "-map", "[aout]",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_m4a,
    ])


# ---------------------------------------------------------------------------
# STEP 5: BUILD 9:16 VERTICAL TIKTOK CREATOR REWARDS CUT (>60s, ~80-90s!)
# ---------------------------------------------------------------------------
def build_vertical_tiktok_cut(shots, timeline, out_mp4):
    # Pick 6 punchy high-tension hook shots (~85-95s total, strictly >60s for Creator Rewards, ends on midnight knock cliffhanger!)
    pick_ids = [1, 3, 4, 12, 27, 43]
    shot_map = {s["id"]: (s, info) for s, info in zip(shots, timeline)}

    # Build static clean 1080x1920 background poster matching The Shelter Log winter sky & snow
    bg_path = f"{WORK_DIR}/vert_bg.png"
    bg = Image.new("RGB", (1080, 1920))
    px = bg.load()
    c_top = (118, 138, 154)
    c_mid = (168, 184, 196)
    c_bot = (28, 34, 42)
    for y in range(1920):
        if y < 600:
            t = y / 600.0
            col = tuple(int(c_top[c]*(1-t) + c_mid[c]*t) for c in range(3))
        elif y < 1260:
            col = (24, 30, 38)
        else:
            t = (y - 1260) / 660.0
            col = tuple(int(24*(1-t) + c_bot[0]*t) if c == 0 else int(30*(1-t) + c_bot[1]*t) if c == 1 else int(38*(1-t) + c_bot[2]*t) for c in range(3))
        for x in range(1080):
            px[x, y] = col

    d = ImageDraw.Draw(bg)
    rng = random.Random(99)
    for _ in range(70):
        sx = rng.randint(20, 1060)
        sy = rng.randint(20, 560)
        r = rng.randint(2, 5)
        d.ellipse([sx-r, sy-r, sx+r, sy+r], fill=(240, 246, 250))

    f_big = load_font(124, bold=True)
    f_sub = load_font(42, bold=True)
    f_cta = load_font(34, bold=True)

    t1 = "DAY 30 • -40°C"
    b1 = d.textbbox((0, 0), t1, font=f_big)
    x1 = (1080 - (b1[2] - b1[0])) // 2 - b1[0]
    y1 = 215 - b1[1]
    for ox in range(-5, 6):
        for oy in range(-5, 6):
            if ox*ox + oy*oy <= 28:
                d.text((x1+ox, y1+oy), t1, font=f_big, fill=(18, 24, 30))
    d.text((x1, y1), t1, font=f_big, fill=(255, 255, 255))

    t2 = "HOW YOU SURVIVE WITHOUT POWER"
    b2 = d.textbbox((0, 0), t2, font=f_sub)
    x2 = (1080 - (b2[2] - b2[0])) // 2 - b2[0]
    y2 = 378 - b2[1]
    for ox in range(-2, 3):
        for oy in range(-2, 3):
            d.text((x2+ox, y2+oy), t2, font=f_sub, fill=(18, 24, 30))
    d.text((x2, y2), t2, font=f_sub, fill=(242, 247, 252))

    # Crisp divider frame around 1080x608 center viewport (y=600..1208)
    d.rectangle([0, 594, 1080, 600], fill=(22, 28, 36))
    d.rectangle([0, 1208, 1080, 1214], fill=(22, 28, 36))

    # Subtle bottom channel watermark (above TikTok safe zone)
    t3 = "THE BUNKER LOG  •  FULL 14-MIN STORY ON YOUTUBE"
    b3 = d.textbbox((0, 0), t3, font=f_cta)
    x3 = (1080 - (b3[2] - b3[0])) // 2 - b3[0]
    y3 = 1610 - b3[1]
    d.text((x3, y3), t3, font=f_cta, fill=(176, 192, 206))
    bg.save(bg_path)

    # Concatenate selected 16:9 clips & build synced 9:16 ASS captions + real Mixkit audio!
    v_list = f"{WORK_DIR}/vert_clips.txt"
    v_shots = []
    v_timeline = []
    cur_t = 0.0
    v_events = []
    with open(v_list, "w") as f:
        for sid in pick_ids:
            s, info = shot_map[sid]
            f.write(f"file '{CLIPS_DIR}/clip_{sid:02d}.mp4'\n")
            v_shots.append(s)
            v_timeline.append({"start": cur_t, "end": cur_t + info["dur"], "dur": info["dur"], "tts_dur": info["tts_dur"]})
            v_events.extend(get_shot_caption_events(s, cur_t, info["tts_dur"]))
            cur_t += info["dur"]

    vert_total = cur_t
    vert_ass = f"{WORK_DIR}/vert_captions.ass"
    write_ass_file(v_events, vert_ass, res_x=1080, res_y=1920, font_size=50, margin_v=435)

    vert_audio = f"{WORK_DIR}/vert_master.m4a"
    build_master_audio(v_shots, v_timeline, vert_total, vert_audio)

    vert_concat = f"{WORK_DIR}/vert_concat.mp4"
    run_cmd([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", v_list, "-c", "copy", vert_concat])

    esc_ass = vert_ass.replace(":", "\\:").replace("'", "\\'")
    fc = (
        "[1:v]scale=1080:608:flags=lanczos[fg];"
        "[0:v][fg]overlay=0:600:shortest=1,"
        f"ass='{esc_ass}',"
        f"fade=t=in:st=0:d=0.4,fade=t=out:st={max(0.5, vert_total - 1.2):.3f}:d=1.2[vout]"
    )
    run_cmd([
        FFMPEG, "-y",
        "-loop", "1", "-i", bg_path,
        "-i", vert_concat,
        "-i", vert_audio,
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "2:a",
        "-t", f"{vert_total:.3f}",
        "-r", str(FPS),
        "-c:v", "h264_videotoolbox", "-b:v", "2600k",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        out_mp4,
    ])
    return vert_total


# ---------------------------------------------------------------------------
# MAIN PIPELINE
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    with open(f"{BASE}/script.json", "r", encoding="utf-8") as f:
        script = json.load(f)

    shots = script["shots"]
    voice = script["voice"]
    rate = script["rate"]
    pitch = script["pitch"]

    print(f"=== STEP 1: Synthesizing {len(shots)} edge-tts voice tracks ({voice}) ===")
    tts_durs = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(synth_one_shot, s, voice, rate, pitch) for s in shots]
        for fut in as_completed(futs):
            sid, d = fut.result()
            tts_durs[sid] = d

    timeline = []
    all_events = []
    cur_t = 0.0
    for s in shots:
        td = tts_durs[s["id"]]
        sd = round(PRE_PAD + td + POST_PAD, 3)
        timeline.append({"start": cur_t, "end": cur_t + sd, "dur": sd, "tts_dur": td})
        all_events.extend(get_shot_caption_events(s, cur_t, td))
        cur_t += sd
    total_dur = cur_t
    print(f"Total runtime: {total_dur:.2f}s ({int(total_dur//60)}:{int(total_dur%60):02d}) across {len(shots)} shots (avg {total_dur/len(shots):.2f}s/shot)")

    # Write exact YouTube chapters file
    chap_lines = []
    for ch in script["chapters"]:
        idx = ch["start_shot"] - 1
        st = timeline[idx]["start"]
        chap_lines.append(f"{int(st//60):02d}:{int(st%60):02d} {ch['title']}")
    with open(f"{BASE}/chapters.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(chap_lines) + "\n")
    print("YouTube Chapters:\n" + "\n".join("  " + l for l in chap_lines))

    ass_path = f"{WORK_DIR}/ep01_v2_captions.ass"
    write_ass_file(all_events, ass_path, res_x=1920, res_y=1080, font_size=46, margin_v=58)

    print("=== STEP 2: Building seamless drifting snow overlays ===")
    snow_heavy = f"{WORK_DIR}/snow_heavy.mov"
    snow_light = f"{WORK_DIR}/snow_light.mov"
    build_snow_loop(snow_heavy, count=155, wind_x=240, fall_y=180, seed=101)
    build_snow_loop(snow_light, count=55, wind_x=80, fall_y=120, seed=202)

    print("=== STEP 3: Rendering all 54 24fps shots in parallel ===")
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = []
        for idx, (s, info) in enumerate(zip(shots, timeline)):
            futs.append(ex.submit(render_one_shot, s, info["dur"], idx == 0, idx == len(shots) - 1, snow_heavy, snow_light))
        done_cnt = 0
        for fut in as_completed(futs):
            sid, _ = fut.result()
            done_cnt += 1
            if done_cnt % 10 == 0 or done_cnt == len(shots):
                print(f"  Rendered {done_cnt}/{len(shots)} shots...")

    print("=== STEP 4: Mastering real Mixkit orchestral score + env + SFX + voice ===")
    master_m4a = f"{WORK_DIR}/master_audio.m4a"
    if not (os.path.exists(master_m4a) and os.path.getsize(master_m4a) > 5_000_000):
        build_master_audio(shots, timeline, total_dur, master_m4a)
    else:
        print("  Reusing cached mastered audio:", master_m4a)

    print("=== STEP 5: Concatenating & burning crisp Shelter Log captions into 1080p master ===")
    concat_list = f"{WORK_DIR}/clips_concat.txt"
    with open(concat_list, "w") as f:
        for s in shots:
            f.write(f"file '{CLIPS_DIR}/clip_{s['id']:02d}.mp4'\n")

    raw_video = f"{WORK_DIR}/full_video_nocaps.mp4"
    run_cmd([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", raw_video])

    full_mp4 = f"{BASE}/ep01_v2_shelter_log_16x9_1080p.mp4"
    esc_ass = ass_path.replace(":", "\\:").replace("'", "\\'")
    run_cmd([
        FFMPEG, "-y",
        "-i", raw_video,
        "-i", master_m4a,
        "-vf", f"ass='{esc_ass}'",
        "-map", "0:v", "-map", "1:a",
        "-c:v", "h264_videotoolbox", "-b:v", "2200k",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        full_mp4,
    ])

    print("=== STEP 6: Exporting 65-second Act 1 Preview Pilot ===")
    pilot_dur = min(65.0, timeline[6]["end"])
    pilot_mp4 = f"{BASE}/ep01_v2_pilot_65s_16x9.mp4"
    run_cmd([
        FFMPEG, "-y",
        "-i", full_mp4,
        "-t", f"{pilot_dur:.2f}",
        "-vf", f"fade=t=out:st={pilot_dur - 1.5:.2f}:d=1.5",
        "-af", f"afade=t=out:st={pilot_dur - 1.5:.2f}:d=1.5",
        "-c:v", "h264_videotoolbox", "-b:v", "2800k",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        pilot_mp4,
    ])

    print("=== STEP 7: Rendering 9:16 Vertical TikTok Creator Rewards Cut (>60s) ===")
    vert_mp4 = f"{BASE}/ep01_v2_vertical_9x16_80s.mp4"
    vert_dur = build_vertical_tiktok_cut(shots, timeline, vert_mp4)

    print("=== STEP 8: Building Visual QA Contact Sheet & Checking Audio Levels ===")
    qa_frames = []
    sample_ts = [5, 115, 290, 460, 650, max(10, int(total_dur) - 22)]
    for i, ts in enumerate(sample_ts):
        fp = f"{WORK_DIR}/qa_f{i}.jpg"
        run_cmd([FFMPEG, "-y", "-ss", str(ts), "-i", full_mp4, "-frames:v", "1", "-update", "1", "-q:v", "2", fp])
        qa_frames.append((f"{ts//60:02d}:{ts%60:02d}", fp))

    sheet = Image.new("RGB", (640 * 3, 360 * 2), (20, 22, 26))
    sd = ImageDraw.Draw(sheet)
    qf = load_font(26, bold=True)
    for idx, (lbl, fp) in enumerate(qa_frames):
        r, c = divmod(idx, 3)
        im = Image.open(fp).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
        sheet.paste(im, (c * 640, r * 360))
        sd.rectangle([c*640 + 520, r*360 + 10, c*640 + 628, r*360 + 44], fill=(0, 0, 0))
        sd.text((c*640 + 530, r*360 + 14), lbl, font=qf, fill=(255, 255, 255))
    sheet.save(f"{BASE}/qa_v2_final_6frames.jpg", quality=90)

    # Also grab 3 frames of the vertical 9:16 TikTok cut!
    v_sheet = Image.new("RGB", (360 * 3, 640), (20, 22, 26))
    for i, ts in enumerate([4, int(vert_dur * 0.48), max(6, int(vert_dur) - 8)]):
        fp = f"{WORK_DIR}/qa_v{i}.jpg"
        run_cmd([FFMPEG, "-y", "-ss", str(ts), "-i", vert_mp4, "-frames:v", "1", "-update", "1", "-q:v", "2", fp])
        im = Image.open(fp).convert("RGB").resize((360, 640), Image.Resampling.LANCZOS)
        v_sheet.paste(im, (i * 360, 0))
    v_sheet.save(f"{BASE}/qa_v2_vertical_3frames.jpg", quality=90)

    # Audio loudness check
    vd = subprocess.run([FFMPEG, "-i", full_mp4, "-af", "volumedetect", "-f", "null", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stderr
    vol_lines = [ln.strip() for ln in vd.splitlines() if "mean_volume" in ln or "max_volume" in ln]

    elapsed = time.time() - t_start
    print("\n" + "=" * 65)
    print(f"V2 RENDER COMPLETE in {elapsed:.1f}s!")
    print(f"  Full 16:9  : {full_mp4} ({os.path.getsize(full_mp4)/1e6:.1f} MB, {total_dur:.1f}s)")
    print(f"  Pilot 65s  : {pilot_mp4} ({os.path.getsize(pilot_mp4)/1e6:.1f} MB, {pilot_dur:.1f}s)")
    print(f"  Vert 9:16  : {vert_mp4} ({os.path.getsize(vert_mp4)/1e6:.1f} MB, {vert_dur:.1f}s)")
    print("  Audio stats:", " | ".join(vol_lines))
    print("=" * 65)


if __name__ == "__main__":
    main()
