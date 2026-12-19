#!/usr/bin/env python3
"""
The Bunker Log — 16:9 Long-Form Survival Documentary & 9:16 Vertical Cut Engine
Author: AACE (WSW)
Crafted 1:1 to rival "The Shelter Log" (12-14 min horizontal YouTube documentary):
  - Hand-drawn vintage watercolor 1920x1080 scenes with smooth Ken Burns motion & 0.4s crossfades
  - Real procedural animated falling snow, flickering warm hearth firelight, & subtle danger vignette
  - Exact top-left archival date/location stamp card ("NOV 14, DAY 01 / NORTHERN PRAIRIE • -12°C")
  - Clean documentary lower-third captions (no loud spammy overlays)
  - Multi-layered Apocalyptic Dread Soundscape:
      * Deep ominous minor cello/sub-bass drone with tension swells
      * Continuous dynamic howling arctic blizzard wind (loud outdoors, muffled indoors)
      * Soft warm wood-stove fire crackle on shelter scenes
      * Synthesized atmospheric SFX (grid power-down, heartbeat, cracking timber, distant siren, 3 steel knocks)
      * Calm, authoritative American male documentary narration (en-US-ChristopherNeural)
  - Auto-generates YouTube chapter timestamps + a 75-85s 9:16 1080p vertical survival cut (>60s for TikTok Creator Rewards!)
"""
from __future__ import annotations
import array
import hashlib
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FFMPEG = "/Users/wu/.local/bin/ffmpeg" if os.path.exists("/Users/wu/.local/bin/ffmpeg") else (shutil.which("ffmpeg") or "ffmpeg")

FONT_STAMP_BOLD = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/System/Library/Fonts/HelveticaNeue.ttc",
]
FONT_STAMP_REG = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/HelveticaNeue.ttc",
]
FONT_SUB = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/HelveticaNeue.ttc",
]


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def get_audio_duration(path: Path) -> float:
    proc = subprocess.run([FFMPEG, "-i", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for line in proc.stderr.splitlines():
        if "Duration:" in line:
            part = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = part.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 15.0


def synth_edge_tts(text: str, out_mp3: Path, voice: str, rate: str, pitch: str):
    import time
    cmd = [
        sys.executable, "-m", "edge_tts",
        "--voice", voice,
        f"--rate={rate}",
        f"--pitch={pitch}",
        "--text", text,
        "--write-media", str(out_mp3),
    ]
    last_err = None
    for attempt in range(5):
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
            if out_mp3.exists() and out_mp3.stat().st_size > 1000:
                return
        except Exception as e:
            last_err = e
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"edge_tts failed after 5 attempts: {last_err}")


def synth_sfx(kind: str, out_path: Path, sr: int = 44100):
    if out_path.exists():
        return
    rng = random.Random(hash(kind) & 0xFFFFFFFF)
    dur_map = {
        "power_down": 1.4, "heartbeat_low": 1.6, "static_dead": 0.9, "wind_gust": 1.8,
        "wind_howl": 2.2, "creak": 1.0, "pipe_crack": 0.85, "water_pour": 1.5,
        "whoosh_soft": 0.9, "fire_crackle": 1.6, "footsteps_snow": 1.5, "chop_wood": 0.8,
        "siren_distant": 2.2, "tree_crack": 0.9, "door_knock": 1.7,
    }
    dur = dur_map.get(kind, 1.0)
    n = int(sr * dur)
    buf = array.array("h", [0] * n)
    lp = 0.0
    for i in range(n):
        t = i / sr
        v = 0.0
        if kind == "power_down":
            # 60Hz hum dropping smoothly down to 18Hz + deep sub thud
            f = 62.0 * math.exp(-t * 2.2) + 18.0
            env = math.exp(-t * 1.9) * min(1.0, t / 0.04)
            thud = math.sin(2 * math.pi * (85 * math.exp(-t * 6) + 32) * t) * math.exp(-t * 5.0) * 0.65
            v = (math.sin(2 * math.pi * f * t) * 0.45 + math.sin(2 * math.pi * f * 2 * t) * 0.18) * env + thud
        elif kind == "heartbeat_low":
            # Double deep ominous lub-dub at t=0.1 and t=0.45 and t=1.0
            for bt, amp in [(0.08, 0.85), (0.36, 0.55), (0.98, 0.72), (1.26, 0.45)]:
                dt = t - bt
                if 0.0 <= dt < 0.25:
                    f = 58 * math.exp(-dt * 12) + 34
                    v += math.sin(2 * math.pi * f * dt) * math.exp(-dt * 16.0) * amp
        elif kind == "static_dead":
            noise = rng.uniform(-1, 1)
            lp = lp * 0.65 + noise * 0.35
            env = math.exp(-t * 3.5) * (0.6 + 0.4 * math.sin(2 * math.pi * 12 * t))
            v = lp * env * 0.45
        elif kind in ("wind_gust", "wind_howl"):
            noise = rng.uniform(-1, 1)
            lp = lp * 0.92 + noise * 0.08
            env = math.sin(math.pi * t / dur) ** 1.2
            whistle_f = 340 + 180 * math.sin(math.pi * t / dur)
            whistle = math.sin(2 * math.pi * whistle_f * t) * 0.14 if kind == "wind_howl" else 0.0
            v = (lp * 1.6 + whistle) * env * 0.55
        elif kind == "creak":
            f = 190 + 70 * math.sin(2 * math.pi * 2.1 * t)
            env = math.sin(math.pi * t / dur) ** 1.6
            v = (math.sin(2 * math.pi * f * t) * 0.35 + math.sin(2 * math.pi * f * 1.48 * t) * 0.25) * env * 0.42
        elif kind in ("pipe_crack", "tree_crack", "chop_wood"):
            noise = rng.uniform(-1, 1)
            crack = noise * math.exp(-t * 28.0) * 0.9
            body = math.sin(2 * math.pi * (140 * math.exp(-t * 12) + 45) * t) * math.exp(-t * 14.0) * 0.7
            if kind == "tree_crack" and t > 0.12:
                crack += noise * math.exp(-(t - 0.12) * 18.0) * 0.55
            v = (crack + body) * 0.78
        elif kind == "water_pour":
            noise = rng.uniform(-1, 1)
            lp = lp * 0.84 + noise * 0.16
            mod = 0.7 + 0.3 * math.sin(2 * math.pi * 6.5 * t)
            env = math.sin(math.pi * t / dur) ** 0.8
            v = lp * mod * env * 0.48
        elif kind == "fire_crackle":
            noise = rng.uniform(-1, 1)
            lp = lp * 0.95 + noise * 0.05
            pop = (rng.uniform(-1, 1) * 0.8) if rng.random() < 0.0022 else 0.0
            env = math.sin(math.pi * t / dur) ** 0.7
            v = (lp * 0.38 + pop) * env * 0.55
        elif kind == "footsteps_snow":
            for st in [0.10, 0.58, 1.05]:
                dt = t - st
                if 0.0 <= dt < 0.22:
                    noise = rng.uniform(-1, 1)
                    lp = lp * 0.72 + noise * 0.28
                    v += lp * math.sin(math.pi * dt / 0.22) * 0.65
        elif kind == "siren_distant":
            # Haunting distant low air-raid / emergency siren
            f = 280 + 170 * math.sin(math.pi * t / dur)
            env = math.sin(math.pi * t / dur) ** 1.1
            v = (math.sin(2 * math.pi * f * t) * 0.5 + math.sin(2 * math.pi * f * 2 * t) * 0.15) * env * 0.26
        elif kind == "door_knock":
            # 3 chilling heavy metallic knocks on frozen steel bunker hatch
            for kt in [0.12, 0.62, 1.12]:
                dt = t - kt
                if 0.0 <= dt < 0.28:
                    metal = (
                        math.sin(2 * math.pi * 112 * dt) * 0.65
                        + math.sin(2 * math.pi * 246 * dt) * 0.35
                        + math.sin(2 * math.pi * 418 * dt) * 0.18
                    ) * math.exp(-dt * 18.0)
                    v += metal * 0.88
        else:
            noise = rng.uniform(-1, 1)
            lp = lp * 0.88 + noise * 0.12
            v = lp * math.sin(math.pi * t / dur) * 0.35
        buf[i] = int(max(-1.0, min(1.0, v)) * 32767)
    with wave.open(str(out_path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(buf.tobytes())


def synth_dread_soundscape(timeline: list[dict], total_dur: float, out_wav: Path, sr: int = 22050):
    """
    Generate a rich, chilling continuous survival documentary ambient bed:
    - Slow dark minor cello/sub-bass drone (D1/A1/D2/F2/A2) with breathing tension swells
    - Dynamic howling arctic blizzard wind (intense on outdoor_blizzard, ominous muffled outdoors/indoors)
    - Warm crackling stove fire bed on indoor_warm scenes
    Rendered at 22050Hz stereo (fast & warm) then upsampled to 44100Hz in FFmpeg master mix.
    """
    if out_wav.exists():
        return
    print(f"Synthesizing {total_dur:.1f}s apocalyptic dread soundscape...")
    n_total = int(math.ceil(total_dur * sr))
    rng = random.Random(424242)

    # Pre-build per-second scene environment lookup for O(1) speed
    sec_env = ["outdoor_wind"] * (int(math.ceil(total_dur)) + 2)
    sec_chapter = [1] * (int(math.ceil(total_dur)) + 2)
    for item in timeline:
        s0 = max(0, int(item["start"]))
        s1 = min(len(sec_env) - 1, int(math.ceil(item["end"])))
        for s in range(s0, s1 + 1):
            sec_env[s] = item.get("env", "outdoor_wind")
            sec_chapter[s] = item.get("chapter", 1)

    chunk_samples = sr  # process 1 second at a time
    lp_wind_l = 0.0
    lp_wind_r = 0.0
    lp_fire = 0.0
    wind_gain = 0.25
    fire_gain = 0.0
    drone_gain = 0.28

    with wave.open(str(out_wav), "w") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)

        for sec_idx in range(0, int(math.ceil(total_dur))):
            env = sec_env[min(sec_idx, len(sec_env) - 1)]
            chap = sec_chapter[min(sec_idx, len(sec_chapter) - 1)]

            # Target gains by environment
            if env == "outdoor_blizzard":
                t_wind, t_fire, t_drone = 0.44, 0.0, 0.34
            elif env == "outdoor_wind":
                t_wind, t_fire, t_drone = 0.28, 0.0, 0.30
            elif env == "indoor_warm":
                t_wind, t_fire, t_drone = 0.09, 0.26, 0.20
            else:  # indoor_cold
                t_wind, t_fire, t_drone = 0.14, 0.0, 0.36

            # Shift chord root slightly on chapters 4, 6 (peak tension) to dark C# minor / D minor
            root = 55.0 if chap in (1, 2, 5, 7) else (51.91 if chap == 4 else 49.0)
            fifth = root * 1.498
            minor3 = root * 2.378
            octv = root * 2.0

            n_here = min(chunk_samples, n_total - sec_idx * sr)
            if n_here <= 0:
                break
            chunk = array.array("h", [0] * (n_here * 2))

            for j in range(n_here):
                t = sec_idx + j / sr
                # Smooth gain interpolation
                wind_gain += (t_wind - wind_gain) * 0.0004
                fire_gain += (t_fire - fire_gain) * 0.0004
                drone_gain += (t_drone - drone_gain) * 0.0004

                # Slow breathing LFOs for eerie dread cello pad
                lfo1 = 0.65 + 0.35 * math.sin(2 * math.pi * 0.065 * t)
                lfo2 = 0.55 + 0.45 * math.sin(2 * math.pi * 0.041 * t + 1.3)
                d_l = (
                    math.sin(2 * math.pi * root * t) * 0.42
                    + math.sin(2 * math.pi * octv * t) * 0.24 * lfo1
                    + math.sin(2 * math.pi * fifth * t) * 0.18 * lfo2
                    + math.sin(2 * math.pi * minor3 * t) * 0.14 * lfo1
                )
                d_r = (
                    math.sin(2 * math.pi * (root + 0.18) * t) * 0.42
                    + math.sin(2 * math.pi * (octv - 0.14) * t) * 0.24 * lfo2
                    + math.sin(2 * math.pi * (fifth + 0.11) * t) * 0.18 * lfo1
                    + math.sin(2 * math.pi * (minor3 - 0.22) * t) * 0.14 * lfo2
                )

                # Stereo howling winter wind (filtered brown/pink noise + ghostly whistle)
                nw_l = rng.uniform(-1.0, 1.0)
                nw_r = rng.uniform(-1.0, 1.0)
                lp_wind_l = lp_wind_l * 0.945 + nw_l * 0.055
                lp_wind_r = lp_wind_r * 0.945 + nw_r * 0.055
                gust = 0.68 + 0.32 * math.sin(2 * math.pi * 0.19 * t) + 0.18 * math.sin(2 * math.pi * 0.08 * t + 2.1)
                whistle = math.sin(2 * math.pi * (295 + 75 * math.sin(2 * math.pi * 0.13 * t)) * t) * 0.035 * gust
                w_l = (lp_wind_l * 2.4 * gust + whistle) * wind_gain
                w_r = (lp_wind_r * 2.4 * gust - whistle * 0.8) * wind_gain

                # Warm stove fire crackle
                f_sig = 0.0
                if fire_gain > 0.005:
                    nf = rng.uniform(-1.0, 1.0)
                    lp_fire = lp_fire * 0.96 + nf * 0.04
                    crackle = rng.uniform(-0.85, 0.85) if rng.random() < 0.0018 else 0.0
                    f_sig = (lp_fire * 1.1 + crackle * 0.42) * fire_gain

                # Master fade in/out
                fade = 1.0
                if t < 1.5:
                    fade = t / 1.5
                elif t > total_dur - 2.0:
                    fade = max(0.0, (total_dur - t) / 2.0)

                out_l = (d_l * drone_gain + w_l + f_sig) * fade * 0.72
                out_r = (d_r * drone_gain + w_r + f_sig) * fade * 0.72
                chunk[j * 2] = int(max(-1.0, min(1.0, out_l)) * 32767)
                chunk[j * 2 + 1] = int(max(-1.0, min(1.0, out_r)) * 32767)

            wf.writeframes(chunk.tobytes())


def fit_cover(im: Image.Image, tw: int, th: int) -> Image.Image:
    im = im.convert("RGB")
    sw, sh = im.size
    sc = max(tw / sw, th / sh)
    nw, nh = int(round(sw * sc)), int(round(sh * sc))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - tw) // 2, (nh - th) // 2
    return im.crop((x0, y0, x0 + tw, y0 + th))


def split_doc_captions(text: str, total_dur: float, max_chars: int = 44) -> list[dict]:
    """Clean documentary subtitles (5-8 words per line, matching The Shelter Log)."""
    words = text.strip().split()
    lines = []
    cur = []
    for w in words:
        cand = " ".join(cur + [w])
        if cur and (len(cand) > max_chars or (len(cur) >= 5 and cur[-1].endswith((".", "!", "?", "—", ",")))):
            lines.append(" ".join(cur))
            cur = [w]
        else:
            cur.append(w)
    if cur:
        if lines and len(cur) <= 2 and len(lines[-1]) + len(" ".join(cur)) < max_chars + 10:
            lines[-1] = lines[-1] + " " + " ".join(cur)
        else:
            lines.append(" ".join(cur))

    total_chars = max(1, sum(len(x) for x in lines))
    out = []
    t0 = 0.0
    for idx, ln in enumerate(lines):
        dt = total_dur * (len(ln) / total_chars)
        t1 = total_dur if idx == len(lines) - 1 else t0 + dt
        out.append({"text": ln, "t0": t0, "t1": t1})
        t0 = t1
    return out


def make_stamp_overlay(W: int, H: int, top_txt: str, sub_txt: str, vertical: bool = False) -> Image.Image:
    """Exact The Shelter Log translucent dark slate archival date/location card (top-left)."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f_top = load_font(FONT_STAMP_BOLD, 46 if not vertical else 44)
    f_sub = load_font(FONT_STAMP_REG, 24 if not vertical else 23)
    b1 = d.textbbox((0, 0), top_txt, font=f_top)
    b2 = d.textbbox((0, 0), sub_txt, font=f_sub)
    bw = max(b1[2] - b1[0], b2[2] - b2[0]) + 48
    bh = (b1[3] - b1[1]) + (b2[3] - b2[1]) + 44
    x0 = 56 if not vertical else 48
    y0 = 48 if not vertical else 140
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=12, fill=(24, 30, 40, 178), outline=(220, 232, 245, 70), width=2)
    d.text((x0 + 24 - b1[0], y0 + 16 - b1[1]), top_txt, font=f_top, fill=(250, 252, 255, 255))
    d.text((x0 + 24 - b2[0], y0 + 24 + (b1[3] - b1[1]) - b2[1]), sub_txt, font=f_sub, fill=(210, 224, 238, 235))
    return ov


def draw_doc_caption(frame: Image.Image, text: str, W: int, H: int, vertical: bool = False):
    if not text:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = load_font(FONT_SUB, 44 if not vertical else 50)
    # Word-wrap if vertical
    lines = [text]
    if vertical:
        words = text.split()
        l1, l2 = [], []
        for w in words:
            if len(" ".join(l1 + [w])) <= 24:
                l1.append(w)
            else:
                l2.append(w)
        lines = [" ".join(l1)] + ([" ".join(l2)] if l2 else [])

    bboxes = [d.textbbox((0, 0), ln, font=f) for ln in lines]
    max_w = max(b[2] - b[0] for b in bboxes)
    line_h = max(b[3] - b[1] for b in bboxes)
    gap = 12
    total_h = line_h * len(lines) + gap * (len(lines) - 1)

    cx = W // 2 if not vertical else (W // 2 - 16)
    cy = H - 108 if not vertical else 1420
    pad_x, pad_y = 26, 16
    x0 = cx - max_w // 2 - pad_x
    y0 = cy - total_h // 2 - pad_y
    x1 = cx + max_w // 2 + pad_x
    y1 = cy + total_h // 2 + pad_y
    d.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=(10, 14, 20, 196))

    yy = y0 + pad_y
    for ln, bb in zip(lines, bboxes):
        lw = bb[2] - bb[0]
        tx = cx - lw // 2 - bb[0]
        d.text((tx, yy - bb[1]), ln, font=f, fill=(252, 252, 255, 255))
        yy += line_h + gap

    frame.paste(ov, (0, 0), ov)


def draw_snow(frame: Image.Image, t: float, heavy: bool, W: int, H: int, particles: list[tuple]):
    d = ImageDraw.Draw(frame, "RGBA")
    count = len(particles) if heavy else len(particles) // 2
    wind_vx = 185.0 if heavy else 72.0
    for idx in range(count):
        x0, y0, vy, r, alpha = particles[idx]
        x = (x0 + wind_vx * t + math.sin(t * 1.4 + idx) * 18.0) % W
        y = (y0 + vy * t) % H
        d.ellipse([x - r, y - r, x + r, y + r], fill=(242, 248, 255, alpha))


def apply_atmosphere(frame: Image.Image, fx: str, t: float, W: int, H: int, particles: list[tuple]):
    if fx in ("snow_light", "snow_heavy"):
        draw_snow(frame, t, fx == "snow_heavy", W, H, particles)
    elif fx == "firelight":
        # Subtle warm amber hearth glow flicker at bottom corners
        pulse = 0.55 + 0.45 * math.sin(t * 7.3) * math.cos(t * 4.1)
        alpha = int(20 + 18 * pulse)
        warm = Image.new("RGB", (W, H), (255, 165, 65))
        frame.paste(Image.blend(frame, warm, alpha / 255.0))
    elif fx == "alarm_red":
        # Subtle dread crimson pulse around screen edges
        pulse = 0.5 + 0.5 * math.sin(t * 3.8)
        d = ImageDraw.Draw(frame, "RGBA")
        a = int(34 + 36 * pulse)
        border = 28
        d.rectangle([0, 0, W, border], fill=(185, 22, 28, a))
        d.rectangle([0, H - border, W, H], fill=(185, 22, 28, a))
        d.rectangle([0, 0, border, H], fill=(185, 22, 28, a))
        d.rectangle([W - border, 0, W, H], fill=(185, 22, 28, a))


def render_episode(work_dir: Path, build_vertical_teaser: bool = True):
    script = json.loads((work_dir / "script.json").read_text(encoding="utf-8"))
    scenes_dir = work_dir / "scenes"
    audio_dir = work_dir / "audio"
    sfx_dir = work_dir / "sfx"
    audio_dir.mkdir(parents=True, exist_ok=True)
    sfx_dir.mkdir(parents=True, exist_ok=True)

    voice = script.get("voice", "en-US-ChristopherNeural")
    rate = script.get("voice_rate", "-4%")
    pitch = script.get("voice_pitch", "-3Hz")

    # 1. Synthesize narration for all scenes + compute exact chapter timestamps
    timeline = []
    cur_t = 0.8  # 0.8s eerie wind/drone intro before narration begins
    prev_ch = 0
    chapter_times = []
    ch_names = {c["id"]: c["name"] for c in script.get("chapters", [])}

    for sc in script["scenes"]:
        if sc["chapter"] != prev_ch:
            if prev_ch != 0:
                cur_t += 0.95  # dramatic pause between chapters
            chapter_times.append((cur_t, ch_names.get(sc["chapter"], f"Chapter {sc['chapter']}")))
            prev_ch = sc["chapter"]

        sig = hashlib.sha1(f"{sc['text']}|{voice}|{rate}|{pitch}".encode("utf-8")).hexdigest()[:10]
        raw_mp3 = audio_dir / f"s{sc['id']:02d}_{sig}.mp3"
        wav_path = audio_dir / f"s{sc['id']:02d}_{sig}.wav"
        if not wav_path.exists() or wav_path.stat().st_size < 1000:
            if not raw_mp3.exists() or raw_mp3.stat().st_size < 1000:
                synth_edge_tts(sc["text"], raw_mp3, voice, rate, pitch)
            af = (
                "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB,"
                "areverse,silenceremove=start_periods=1:start_duration=0.04:start_threshold=-42dB,areverse"
            )
            subprocess.run(
                [FFMPEG, "-y", "-i", str(raw_mp3), "-af", af, "-ar", "44100", "-ac", "1", str(wav_path)],
                check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
        dur = get_audio_duration(wav_path)
        gap = 0.65 if sc["id"] < len(script["scenes"]) else 1.8
        sfx_kind = sc.get("sfx", "wind_gust")
        sfx_path = sfx_dir / f"sfx_{sfx_kind}.wav"
        synth_sfx(sfx_kind, sfx_path)
        timeline.append({
            **sc,
            "wav": str(wav_path),
            "sfx_path": str(sfx_path),
            "start": cur_t,
            "end": cur_t + dur + gap,
            "dur": dur,
            "captions": split_doc_captions(sc["text"], dur, max_chars=52),
            "captions_v": split_doc_captions(sc["text"], dur, max_chars=28),
        })
        cur_t += dur + gap

    total_dur = cur_t
    print(f"=== TOTAL 16:9 DOCUMENTARY DURATION: {int(total_dur//60):02d}:{int(total_dur%60):02d} ({total_dur:.2f}s) ===")

    # Save YouTube description with exact chapters
    ch_lines = []
    for ts, nm in chapter_times:
        if ts < 1.0:
            ts = 0.0
        ch_lines.append(f"{int(ts//60):02d}:{int(ts%60):02d} {nm}")
    (work_dir / "youtube_chapters.txt").write_text("\n".join(ch_lines) + "\n", encoding="utf-8")
    print("Chapters:\n" + "\n".join(ch_lines))

    # 2. Synthesize continuous apocalyptic dread ambient bed
    ambient_wav = audio_dir / "dread_soundscape.wav"
    synth_dread_soundscape(timeline, total_dur, ambient_wav)

    # 3. Mix Master Audio (Voice + Real SFX + Continuous Apocalyptic Dread Soundscape)
    master_m4a = audio_dir / "master_16x9.m4a"
    inputs = ["-i", str(ambient_wav)]
    f_parts = [f"[0:a]aresample=44100,volume=0.68[amb]"]
    mix_labels = ["[amb]"]
    idx = 1
    for item in timeline:
        ms = int(round(item["start"] * 1000))
        inputs += ["-i", item["wav"]]
        f_parts.append(f"[{idx}:a]adelay={ms}|{ms},volume=1.35[v{idx}]")
        mix_labels.append(f"[v{idx}]")
        idx += 1

        inputs += ["-i", item["sfx_path"]]
        sms = max(0, ms - 120)
        f_parts.append(f"[{idx}:a]adelay={sms}|{sms},volume=0.45[s{idx}]")
        mix_labels.append(f"[s{idx}]")
        idx += 1

    f_parts.append(
        "".join(mix_labels)
        + f"amix=inputs={len(mix_labels)}:normalize=0:duration=longest,"
        + "highpass=f=35,acompressor=threshold=-16dB:ratio=2.8:attack=12:release=120,"
        + f"alimiter=limit=0.95,atrim=0:{total_dur:.2f}[aout]"
    )
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *inputs,
         "-filter_complex", ";".join(f_parts), "-map", "[aout]",
         "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", str(master_m4a)],
        check=True
    )
    print(f"Master audio mixed: {master_m4a}")

    # 4. Render 16:9 1920x1080 @ 24fps Cinema Documentary MP4
    W, H, FPS = 1920, 1080, 24
    total_frames = int(math.ceil(total_dur * FPS))
    out_mp4 = work_dir / f"{script['episode_id']}_16x9_1080p.mp4"

    # Snow particles pool
    rng = random.Random(1880)
    particles = [
        (rng.uniform(0, W), rng.uniform(0, H), rng.uniform(95, 220), rng.uniform(1.8, 4.4), rng.randint(115, 220))
        for _ in range(110)
    ]

    # Cache oversampled images lazily (keep only current & next in RAM to stay super light & fast)
    stamp_cache = {}
    img_cache = {}

    def get_scene_img(fname: str) -> Image.Image:
        if fname not in img_cache:
            if len(img_cache) > 4:
                img_cache.pop(next(iter(img_cache)))
            img_cache[fname] = fit_cover(Image.open(scenes_dir / fname), int(W * 1.10), int(H * 1.10))
        return img_cache[fname]

    def get_stamp(sid: int, top_t: str, sub_t: str) -> Image.Image:
        if sid not in stamp_cache:
            stamp_cache[sid] = make_stamp_overlay(W, H, top_t, sub_t, vertical=False)
        return stamp_cache[sid]

    ff_cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", str(master_m4a),
        "-c:v", "h264_videotoolbox", "-b:v", "7500k", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(out_mp4)
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

    qa_frames = []
    qa_targets = {
        int(3.0 * FPS),
        int(total_dur * 0.18 * FPS),
        int(total_dur * 0.38 * FPS),
        int(total_dur * 0.58 * FPS),
        int(total_dur * 0.78 * FPS),
        int(total_dur * 0.94 * FPS),
    }

    tl_idx = 0
    for fi in range(total_frames):
        t = fi / FPS
        while tl_idx < len(timeline) - 1 and t >= timeline[tl_idx]["end"]:
            tl_idx += 1
        item = timeline[tl_idx]
        lt = max(0.0, t - item["start"])
        seg_len = max(1.0, item["end"] - item["start"])
        frac = min(1.0, lt / seg_len)

        src = get_scene_img(item["scene"])
        sw, sh = src.size
        # Gentle cinematic Ken Burns slow zoom + subtle drift
        zoom = (1.01 + 0.065 * frac) if (item["id"] % 2 == 1) else (1.075 - 0.065 * frac)
        cw = int(W / zoom)
        ch = int(H / zoom)
        scale_src = sw / W
        scw = min(sw, int(cw * scale_src))
        sch = min(sh, int(ch * scale_src))
        drift_dir = 1 if (item["id"] % 2 == 0) else -1
        drift_x = int(drift_dir * 32 * frac)
        cx0 = max(0, min(sw - scw, (sw - scw) // 2 + drift_x))
        cy0 = max(0, min(sh - sch, (sh - sch) // 2))
        frame = src.crop((cx0, cy0, cx0 + scw, cy0 + sch)).resize((W, H), Image.Resampling.BILINEAR)

        # Smooth 0.45s fade-in at scene start & dark fade at beginning/end
        if tl_idx > 0 and lt < 0.45:
            prev_item = timeline[tl_idx - 1]
            psrc = get_scene_img(prev_item["scene"])
            pframe = psrc.crop(((sw - W) // 2, (sh - H) // 2, (sw - W) // 2 + W, (sh - H) // 2 + H))
            frame = Image.blend(pframe, frame, lt / 0.45)
        elif t < 0.7:
            frame = Image.blend(Image.new("RGB", (W, H), (8, 12, 18)), frame, t / 0.7)
        elif t > total_dur - 1.2:
            frame = Image.blend(frame, Image.new("RGB", (W, H), (8, 12, 18)), min(1.0, (t - (total_dur - 1.2)) / 1.2))

        # Procedural atmospheric overlay (falling snow / warm firelight / crimson dread pulse)
        apply_atmosphere(frame, item.get("fx", "none"), t, W, H, particles)

        # Top-left archival stamp card
        st = get_stamp(item["id"], item["stamp_top"], item["stamp_sub"])
        frame.paste(st, (0, 0), st)

        # Clean documentary caption
        if t >= item["start"]:
            for cp in item["captions"]:
                if cp["t0"] <= lt <= cp["t1"] + 0.08:
                    draw_doc_caption(frame, cp["text"], W, H, vertical=False)
                    break

        if fi in qa_targets:
            qa_frames.append(frame.resize((640, 360), Image.Resampling.LANCZOS))
        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"16:9 FFmpeg encode failed rc={rc}")

    # Save 6-frame 16:9 QA grid
    if qa_frames:
        grid = Image.new("RGB", (640 * 3 + 20, 360 * 2 + 10), (14, 18, 26))
        for i, qf in enumerate(qa_frames[:6]):
            grid.paste(qf, ((i % 3) * 650, (i // 3) * 370))
        qa_path = work_dir / "qa_16x9_6frames.jpg"
        grid.save(qa_path, "JPEG", quality=92)
        print(f"16:9 QA Grid saved: {qa_path}")

    print(f"SUCCESS 16:9 DOCUMENTARY: {out_mp4} ({out_mp4.stat().st_size / 1e6:.2f} MB, {total_dur:.2f}s)")

    # 5. Build 75-85s 9:16 Vertical Survival Cut (>60s for TikTok Creator Rewards + Reels + Shorts!)
    if build_vertical_teaser:
        pick_ids = [1, 2, 6, 12, 17, 30]  # 6 peak-tension scenes (~75-85s total!)
        v_items = []
        v_t = 0.16
        for sid in pick_ids:
            orig = next(x for x in timeline if x["id"] == sid)
            gap = 0.45
            v_items.append({
                **orig,
                "start": v_t,
                "end": v_t + orig["dur"] + gap,
            })
            v_t += orig["dur"] + gap
        v_dur = v_t + 0.8
        print(f"Building 9:16 Vertical Survival Cut ({v_dur:.2f}s, >60s TikTok Creator Rewards ready)...")

        v_amb = audio_dir / "dread_vertical.wav"
        synth_dread_soundscape(v_items, v_dur, v_amb)
        v_m4a = audio_dir / "master_9x16.m4a"
        vin = ["-i", str(v_amb)]
        vfp = ["[0:a]aresample=44100,volume=0.72[amb]"]
        vml = ["[amb]"]
        vix = 1
        for it in v_items:
            ms = int(round(it["start"] * 1000))
            vin += ["-i", it["wav"]]
            vfp.append(f"[{vix}:a]adelay={ms}|{ms},volume=1.35[v{vix}]")
            vml.append(f"[v{vix}]")
            vix += 1
            vin += ["-i", it["sfx_path"]]
            vfp.append(f"[{vix}:a]adelay={max(0, ms - 100)}|{max(0, ms - 100)},volume=0.48[s{vix}]")
            vml.append(f"[s{vix}]")
            vix += 1
        vfp.append(
            "".join(vml)
            + f"amix=inputs={len(vml)}:normalize=0:duration=longest,"
            + "highpass=f=35,acompressor=threshold=-16dB:ratio=2.8:attack=12:release=120,"
            + f"alimiter=limit=0.95,atrim=0:{v_dur:.2f}[aout]"
        )
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *vin,
             "-filter_complex", ";".join(vfp), "-map", "[aout]",
             "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", str(v_m4a)],
            check=True
        )

        VW, VH, VFPS = 1080, 1920, 24
        v_frames = int(math.ceil(v_dur * VFPS))
        v_mp4 = work_dir / f"{script['episode_id']}_9x16_vertical_cut.mp4"
        cover9 = fit_cover(Image.open(work_dir.parent / "brand_kit" / "ep01_vertical_cover_1080x1920.jpg"), VW, VH)
        v_particles = [
            (rng.uniform(0, VW), rng.uniform(0, VH), rng.uniform(120, 260), rng.uniform(2.0, 4.8), rng.randint(120, 225))
            for _ in range(90)
        ]
        v_cache = {it["scene"]: fit_cover(Image.open(scenes_dir / it["scene"]), int(VW * 1.14), int(VH * 1.14)) for it in v_items}
        v_stamps = {it["id"]: make_stamp_overlay(VW, VH, it["stamp_top"], it["stamp_sub"], vertical=True) for it in v_items}

        v_cmd = [
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", str(VFPS), "-i", "pipe:0",
            "-i", str(v_m4a),
            "-c:v", "h264_videotoolbox", "-b:v", "7500k", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(v_mp4)
        ]
        vproc = subprocess.Popen(v_cmd, stdin=subprocess.PIPE)
        v_idx = 0
        for fi in range(v_frames):
            t = fi / VFPS
            if t < 0.16:
                frame = cover9.copy()
            else:
                while v_idx < len(v_items) - 1 and t >= v_items[v_idx]["end"]:
                    v_idx += 1
                it = v_items[v_idx]
                lt = max(0.0, t - it["start"])
                frac = min(1.0, lt / max(1.0, it["end"] - it["start"]))
                src = v_cache[it["scene"]]
                sw, sh = src.size
                zoom = 1.02 + 0.08 * frac
                cw, ch = int(VW / zoom), int(VH / zoom)
                sc = sw / VW
                scw, sch = min(sw, int(cw * sc)), min(sh, int(ch * sc))
                drift = int((1 if it["id"] % 2 == 0 else -1) * 35 * frac)
                cx0 = max(0, min(sw - scw, (sw - scw) // 2 + drift))
                cy0 = max(0, min(sh - sch, (sh - sch) // 2))
                frame = src.crop((cx0, cy0, cx0 + scw, cy0 + sch)).resize((VW, VH), Image.Resampling.BILINEAR)
                apply_atmosphere(frame, it.get("fx", "none"), t, VW, VH, v_particles)
                st = v_stamps[it["id"]]
                frame.paste(st, (0, 0), st)
                for cp in it["captions_v"]:
                    if cp["t0"] <= lt <= cp["t1"] + 0.08:
                        draw_doc_caption(frame, cp["text"], VW, VH, vertical=True)
                        break
            vproc.stdin.write(frame.tobytes())
        vproc.stdin.close()
        vrc = vproc.wait()
        if vrc != 0:
            raise RuntimeError(f"9:16 FFmpeg encode failed rc={vrc}")
        print(f"SUCCESS 9:16 VERTICAL CUT: {v_mp4} ({v_mp4.stat().st_size / 1e6:.2f} MB, {v_dur:.2f}s)")


if __name__ == "__main__":
    render_episode(Path(sys.argv[1]))
