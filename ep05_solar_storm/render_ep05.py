#!/usr/bin/env python3
"""
THE BUNKER LOG — Episode 5 (30 Days After a Solar Storm Wiped Out the Power Grid) Studio Renderer
Author: AACE
Reuses build_bunker_log_v2.py real Mixkit mastering + 24fps clean flat-2D motion engine,
composes the minimalist 1:1 The Shelter Log 'X45' & 'DAY 30' 16:9 covers,
renders animation-tuned 1080p full 16:9 master + >60s 9:16 vertical Short, and builds visual QA sheets.
"""

import os
import sys
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from PIL import Image, ImageDraw

sys.path.insert(0, "/Users/wu/.gemini/antigravity/scratch/the-bunker-log/v2_shelter_log")
import build_bunker_log_v2 as v2

EP5 = "/Users/wu/.gemini/antigravity/scratch/the-bunker-log/ep05_solar_storm"
v2.BASE = EP5
v2.SCENES_DIR = f"{EP5}/scenes"
v2.TTS_DIR = f"{EP5}/tts_cache"
v2.WORK_DIR = f"{EP5}/work"
v2.CLIPS_DIR = f"{EP5}/work/clips"
v2.BADGES_DIR = f"{EP5}/work/badges"
v2.ENV_DIR = f"{EP5}/work/env"
for d in (v2.SCENES_DIR, v2.TTS_DIR, v2.WORK_DIR, v2.CLIPS_DIR, v2.BADGES_DIR, v2.ENV_DIR):
    os.makedirs(d, exist_ok=True)


def compose_minimal_solar_thumb(raw_path, out_path, label="X45"):
    im = Image.open(raw_path).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(im)
    f_big = v2.load_font(156, bold=True)
    b = d.textbbox((0, 0), label, font=f_big)
    tw = b[2] - b[0]
    x = 1280 - tw - 74 - b[0]
    y = 54 - b[1]
    for ox in range(-6, 7):
        for oy in range(-6, 7):
            if ox * ox + oy * oy <= 40:
                d.text((x + ox, y + oy), label, font=f_big, fill=(10, 22, 26))
    d.text((x, y), label, font=f_big, fill=(255, 255, 255))
    im.save(out_path, quality=94)


def render_ep05_vertical(shots, timeline, out_mp4):
    # 5 highest-tension solar storm beats (~95-100s, strictly >60s for Creator Rewards + Shorts)
    pick_ids = [1, 3, 5, 8, 29]
    shot_map = {s["id"]: (s, info) for s, info in zip(shots, timeline)}

    bg_path = f"{v2.WORK_DIR}/ep05_vert_bg.png"
    bg = Image.new("RGB", (1080, 1920))
    px = bg.load()
    c_top, c_mid, c_bot = (14, 48, 56), (34, 96, 86), (12, 18, 26)
    for y in range(1920):
        if y < 600:
            t = y / 600.0
            col = tuple(int(c_top[c] * (1 - t) + c_mid[c] * t) for c in range(3))
        elif y < 1260:
            col = (14, 22, 30)
        else:
            t = (y - 1260) / 660.0
            col = tuple(int(14 * (1 - t) + c_bot[0] * t) if c == 0 else int(22 * (1 - t) + c_bot[1] * t) if c == 1 else int(30 * (1 - t) + c_bot[2] * t) for c in range(3))
        for x in range(1080):
            px[x, y] = col

    d = ImageDraw.Draw(bg)
    f_big = v2.load_font(94, bold=True)
    f_sub = v2.load_font(38, bold=True)
    f_cta = v2.load_font(34, bold=True)

    t1 = "X45 • DAY 30"
    b1 = d.textbbox((0, 0), t1, font=f_big)
    x1 = (1080 - (b1[2] - b1[0])) // 2 - b1[0]
    y1 = 215 - b1[1]
    for ox in range(-5, 6):
        for oy in range(-5, 6):
            if ox * ox + oy * oy <= 28:
                d.text((x1 + ox, y1 + oy), t1, font=f_big, fill=(10, 20, 24))
    d.text((x1, y1), t1, font=f_big, fill=(255, 255, 255))

    t2 = "SOLAR STORM WIPED OUT THE GRID"
    b2 = d.textbbox((0, 0), t2, font=f_sub)
    x2 = (1080 - (b2[2] - b2[0])) // 2 - b2[0]
    y2 = 378 - b2[1]
    for ox in range(-2, 3):
        for oy in range(-2, 3):
            d.text((x2 + ox, y2 + oy), t2, font=f_sub, fill=(10, 20, 24))
    d.text((x2, y2), t2, font=f_sub, fill=(224, 252, 238))

    d.rectangle([0, 594, 1080, 600], fill=(10, 18, 24))
    d.rectangle([0, 1208, 1080, 1214], fill=(10, 18, 24))

    t3 = "THE BUNKER LOG  •  EP. 05 ON YOUTUBE"
    b3 = d.textbbox((0, 0), t3, font=f_cta)
    x3 = (1080 - (b3[2] - b3[0])) // 2 - b3[0]
    y3 = 1615 - b3[1]
    d.text((x3, y3), t3, font=f_cta, fill=(182, 224, 210))
    bg.save(bg_path)

    clist = f"{v2.WORK_DIR}/ep05_vert_clips.txt"
    v_shots, v_tl, v_events = [], [], []
    ct = 0.0
    with open(clist, "w") as f:
        for sid in pick_ids:
            s, info = shot_map[sid]
            f.write(f"file '{v2.CLIPS_DIR}/clip_{sid:02d}.mp4'\n")
            v_shots.append(s)
            v_tl.append({"start": ct, "end": ct + info["dur"], "dur": info["dur"], "tts_dur": info["tts_dur"]})
            v_events.extend(v2.get_shot_caption_events(s, ct, info["tts_dur"]))
            ct += info["dur"]

    ass_p = f"{v2.WORK_DIR}/ep05_vert_caps.ass"
    v2.write_ass_file(v_events, ass_p, res_x=1080, res_y=1920, font_size=48, margin_v=435)
    aud_p = f"{v2.WORK_DIR}/ep05_vert_aud.m4a"
    v2.build_master_audio(v_shots, v_tl, ct, aud_p)
    cat_p = f"{v2.WORK_DIR}/ep05_vert_cat.mp4"
    v2.run_cmd([v2.FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", clist, "-c", "copy", cat_p])

    esc_ass = ass_p.replace(":", "\\:").replace("'", "\\'")
    fc = (
        "[1:v]scale=1080:608:flags=lanczos[fg];"
        "[0:v][fg]overlay=0:600:shortest=1,"
        f"ass='{esc_ass}',"
        f"fade=t=in:st=0:d=0.4,fade=t=out:st={max(0.5, ct - 1.2):.3f}:d=1.2[vout]"
    )
    v2.run_cmd([
        v2.FFMPEG, "-y", "-loop", "1", "-i", bg_path, "-i", cat_p, "-i", aud_p,
        "-filter_complex", fc, "-map", "[vout]", "-map", "2:a",
        "-t", f"{ct:.3f}", "-r", str(v2.FPS),
        "-c:v", "h264_videotoolbox", "-b:v", "2600k", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", out_mp4
    ])
    return ct


def main():
    t0 = time.time()
    with open(f"{EP5}/script.json", "r", encoding="utf-8") as f:
        script = json.load(f)
    shots = script["shots"]

    missing = [s["id"] for s in shots if not os.path.exists(f"{v2.SCENES_DIR}/shot_{s['id']:02d}.jpg")]
    if missing:
        raise RuntimeError(f"Missing Ep05 scenes: {missing}")

    if os.path.exists(f"{EP5}/cover_raw.jpg"):
        compose_minimal_solar_thumb(f"{EP5}/cover_raw.jpg", f"{EP5}/ep05_thumbnail_minimal_x45.jpg", "X45")
        compose_minimal_solar_thumb(f"{EP5}/cover_raw.jpg", f"{EP5}/ep05_thumbnail_minimal_day30.jpg", "DAY 30")

    timeline, all_events = [], []
    cur_t = 0.0
    for s in shots:
        td = v2.probe_duration(f"{v2.TTS_DIR}/shot_{s['id']:02d}.mp3")
        sd = round(v2.PRE_PAD + td + v2.POST_PAD, 3)
        timeline.append({"start": cur_t, "end": cur_t + sd, "dur": sd, "tts_dur": td})
        all_events.extend(v2.get_shot_caption_events(s, cur_t, td))
        cur_t += sd
    total_dur = cur_t

    # Write chapters.txt from true probed timeline
    chapters_lines = []
    for ch in script["chapters"]:
        st = timeline[ch["start_shot"] - 1]["start"]
        mm, ss = divmod(int(round(st)), 60)
        chapters_lines.append(f"{mm:02d}:{ss:02d} {ch['title']}")
    with open(f"{EP5}/chapters.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(chapters_lines) + "\n")

    ass_path = f"{v2.WORK_DIR}/ep05_captions.ass"
    v2.write_ass_file(all_events, ass_path, res_x=1920, res_y=1080, font_size=46, margin_v=58)

    snow_heavy = "/Users/wu/.gemini/antigravity/scratch/the-bunker-log/v2_shelter_log/work/snow_heavy.mov"
    snow_light = "/Users/wu/.gemini/antigravity/scratch/the-bunker-log/v2_shelter_log/work/snow_light.mov"

    print(f"=== EP05: Rendering {len(shots)} shots @ 24fps ===")
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [
            ex.submit(v2.render_one_shot, s, info["dur"], idx == 0, idx == len(shots) - 1, snow_heavy, snow_light)
            for idx, (s, info) in enumerate(zip(shots, timeline))
        ]
        done = 0
        for fut in as_completed(futs):
            fut.result()
            done += 1
            if done % 10 == 0 or done == len(shots):
                print(f"  Rendered {done}/{len(shots)} shots...")

    master_m4a = f"{v2.WORK_DIR}/master_audio.m4a"
    if not (os.path.exists(master_m4a) and os.path.getsize(master_m4a) > 4_000_000):
        v2.build_master_audio(shots, timeline, total_dur, master_m4a)

    concat_list = f"{v2.WORK_DIR}/ep05_concat.txt"
    with open(concat_list, "w") as f:
        for s in shots:
            f.write(f"file '{v2.CLIPS_DIR}/clip_{s['id']:02d}.mp4'\n")
    raw_vid = f"{v2.WORK_DIR}/ep05_nocaps.mp4"
    v2.run_cmd([v2.FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", raw_vid])

    full_mp4 = f"{EP5}/ep05_solar_storm_x45_16x9_1080p.mp4"
    esc_ass = ass_path.replace(":", "\\:").replace("'", "\\'")
    v2.run_cmd([
        v2.FFMPEG, "-y", "-i", raw_vid, "-i", master_m4a,
        "-vf", f"ass='{esc_ass}'", "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-tune", "animation",
        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
        full_mp4,
    ])

    vert_mp4 = f"{EP5}/ep05_solar_storm_x45_vertical_9x16.mp4"
    v_dur = render_ep05_vertical(shots, timeline, vert_mp4)

    sample_ts = [5, 110, 240, 380, 520, max(10, int(total_dur) - 20)]
    sheet = Image.new("RGB", (640 * 3, 360 * 2), (20, 22, 26))
    sd = ImageDraw.Draw(sheet)
    qf = v2.load_font(26, bold=True)
    for idx, ts in enumerate(sample_ts):
        fp = f"{v2.WORK_DIR}/qa_ep05_{idx}.jpg"
        v2.run_cmd([v2.FFMPEG, "-y", "-ss", str(ts), "-i", full_mp4, "-frames:v", "1", "-update", "1", "-q:v", "2", fp])
        r, c = divmod(idx, 3)
        sheet.paste(Image.open(fp).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS), (c * 640, r * 360))
        sd.rectangle([c * 640 + 520, r * 360 + 10, c * 640 + 628, r * 360 + 44], fill=(0, 0, 0))
        sd.text((c * 640 + 530, r * 360 + 14), f"{ts // 60:02d}:{ts % 60:02d}", font=qf, fill=(255, 255, 255))
    sheet.save(f"{EP5}/qa_ep05_final_6frames.jpg", quality=90)

    v_ts = [4, max(10, int(v_dur // 2)), max(12, int(v_dur) - 10)]
    vsheet = Image.new("RGB", (360 * 3, 640), (20, 22, 26))
    for idx, ts in enumerate(v_ts):
        fp = f"{v2.WORK_DIR}/qa_ep05_v_{idx}.jpg"
        v2.run_cmd([v2.FFMPEG, "-y", "-ss", str(ts), "-i", vert_mp4, "-frames:v", "1", "-update", "1", "-q:v", "2", fp])
        vsheet.paste(Image.open(fp).convert("RGB").resize((360, 640), Image.Resampling.LANCZOS), (idx * 360, 0))
    vsheet.save(f"{EP5}/qa_ep05_vert_3frames.jpg", quality=90)

    print(f"EP05 COMPLETE in {time.time() - t0:.1f}s!")
    print(f"  Full 16:9 : {full_mp4} ({os.path.getsize(full_mp4)/1e6:.1f} MB, {total_dur:.1f}s)")
    print(f"  Vert 9:16 : {vert_mp4} ({os.path.getsize(vert_mp4)/1e6:.1f} MB, {v_dur:.1f}s)")


if __name__ == "__main__":
    main()
