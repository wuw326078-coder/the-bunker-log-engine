#!/usr/bin/env python3
"""Build polished The Bunker Log brand kit & Episode 1 thumbnails."""
from pathlib import Path
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BRAIN = Path("/Users/wu/.gemini/antigravity/brain/7029ce3e-6797-4ce2-8a57-29728172925d")
OUT = Path("/Users/wu/.gemini/antigravity/scratch/the-bunker-log/brand_kit")
OUT.mkdir(parents=True, exist_ok=True)

AVATAR_RAW = BRAIN / "shelter_log_avatar_fullbleed_1797719908518.jpg"
BANNER_RAW = BRAIN / "shelter_log_banner_fullbleed_1797719903660.jpg"
THUMB16_RAW = BRAIN / "cold_front_survival_thumbnail_fullbleed_1797719916065.jpg"
COVER9_RAW = BRAIN / "shelter_log_blizzard_cover_1797719890516.jpg"

FONT_BOLD = [
    "/System/Library/Fonts/Supplemental/Impact.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/System/Library/Fonts/HelveticaNeue.ttc",
]
FONT_CLEAN = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
]

def load_font(cands, size):
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()

def fit_cover(im: Image.Image, tw: int, th: int) -> Image.Image:
    im = im.convert("RGB")
    sw, sh = im.size
    sc = max(tw / sw, th / sh)
    nw, nh = int(round(sw * sc)), int(round(sh * sc))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - tw) // 2, (nh - th) // 2
    return im.crop((x0, y0, x0 + tw, y0 + th))

# 1. Unified Avatar (1024x1024, crisp clean art)
av = fit_cover(Image.open(AVATAR_RAW), 1024, 1024)
av.save(OUT / "avatar_1024.jpg", "JPEG", quality=95)

# 2. YouTube Channel Banner (2560x1440; text inside central 1546x423 safe area)
bn = fit_cover(Image.open(BANNER_RAW), 2560, 1440).convert("RGBA")
ov = Image.new("RGBA", bn.size, (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
# Soft seamless full-width dark band across center safe zone (zero hard edge!)
for y in range(470, 970):
    dist = abs(y - 720) / 250.0
    a = int(140 * max(0.0, 1.0 - dist * dist) ** 1.4)
    d.line([(0, y), (2560, y)], fill=(10, 16, 28, a))
bn = Image.alpha_composite(bn, ov)
d = ImageDraw.Draw(bn)

f_title = load_font(FONT_BOLD, 162)
title = "THE BUNKER LOG"
tb = d.textbbox((0, 0), title, font=f_title)
tw, th = tb[2] - tb[0], tb[3] - tb[1]
tx = (2560 - tw) // 2 - tb[0]
ty = 620 - tb[1]
d.text((tx + 8, ty + 10), title, font=f_title, fill=(0, 0, 0, 220), stroke_width=10, stroke_fill=(0, 0, 0, 220))
d.text((tx, ty), title, font=f_title, fill=(248, 250, 255, 255), stroke_width=10, stroke_fill=(12, 18, 28, 255))

f_sub = load_font(FONT_CLEAN, 46)
sub = "EXTREME SURVIVAL  •  DOOMSDAY ARCHIVES  •  NEW EPISODES WEEKLY"
sb = d.textbbox((0, 0), sub, font=f_sub)
sw = sb[2] - sb[0]
sx = (2560 - sw) // 2 - sb[0]
sy = 805 - sb[1]
d.rounded_rectangle([sx - 34, sy - 16, sx + sw + 34, sy + (sb[3]-sb[1]) + 18], radius=16, fill=(14, 20, 32, 210), outline=(255, 205, 65, 220), width=3)
d.text((sx, sy), sub, font=f_sub, fill=(255, 216, 75, 255))
bn.convert("RGB").save(OUT / "youtube_banner_2560x1440.jpg", "JPEG", quality=94)

# 3. Facebook Cover (1640x624)
fb = fit_cover(bn.convert("RGB"), 1640, 624)
# Actually crop cleanly from center of YouTube banner so text sits right in the middle!
bn_rgb = bn.convert("RGB")
fb_crop = bn_rgb.crop((0, 250, 2560, 1224)).resize((1640, 624), Image.Resampling.LANCZOS)
fb_crop.save(OUT / "facebook_cover_1640x624.jpg", "JPEG", quality=94)

# 4. Episode 1 16:9 YouTube Viral Thumbnail (1280x720) — matches The Cold Front / The Shelter Log!
t16 = fit_cover(Image.open(THUMB16_RAW), 1280, 720).convert("RGBA")
ov16 = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
d16 = ImageDraw.Draw(ov16)
# Subtle top-right storm darkening so giant -40°C pops cleanly
for x in range(580, 1280):
    fx = (x - 580) / 700.0
    for y in range(0, 380):
        fy = 1.0 - (y / 380.0)
        a = int(125 * fx * fy)
        if a > 0:
            d16.point((x, y), fill=(8, 14, 26, a))
t16 = Image.alpha_composite(t16, ov16)
d16 = ImageDraw.Draw(t16)

# Giant crisp "-40°C" in upper-right sky
f_big = load_font(FONT_BOLD, 198)
big_txt = "-40°C"
bb = d16.textbbox((0, 0), big_txt, font=f_big)
bw, bh = bb[2] - bb[0], bb[3] - bb[1]
bx = 1230 - bw - bb[0]
by = 34 - bb[1]
d16.text((bx + 10, by + 12), big_txt, font=f_big, fill=(0, 0, 0, 235), stroke_width=14, stroke_fill=(0, 0, 0, 235))
d16.text((bx, by), big_txt, font=f_big, fill=(255, 255, 255, 255), stroke_width=14, stroke_fill=(10, 16, 26, 255))

# Crimson survival stamp right under "-40°C": "30 DAYS • NO POWER"
f_pill = load_font(FONT_BOLD, 54)
pill_txt = "30 DAYS • NO POWER"
pb = d16.textbbox((0, 0), pill_txt, font=f_pill)
pw, ph = pb[2] - pb[0], pb[3] - pb[1]
px1 = 1226
px0 = px1 - pw - 52
py0 = 248
py1 = py0 + ph + 28
d16.rounded_rectangle([px0 + 6, py0 + 8, px1 + 6, py1 + 8], radius=16, fill=(0, 0, 0, 220))
d16.rounded_rectangle([px0, py0, px1, py1], radius=16, fill=(215, 28, 36, 255), outline=(255, 255, 255, 255), width=5)
d16.text((px0 + 26 - pb[0], py0 + 13 - pb[1]), pill_txt, font=f_pill, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))

t16.convert("RGB").save(OUT / "ep01_thumbnail_1280x720.jpg", "JPEG", quality=95)

# 5. Episode 1 9:16 Vertical Cover (1080x1920)
c9 = fit_cover(Image.open(COVER9_RAW), 1080, 1920).convert("RGBA")
ov9 = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
d9 = ImageDraw.Draw(ov9)
for y in range(620):
    a = int(175 * (1.0 - y / 620.0) ** 1.15)
    d9.line([(0, y), (1080, y)], fill=(8, 14, 24, a))
c9 = Image.alpha_composite(c9, ov9)
d9 = ImageDraw.Draw(c9)

f_b9 = load_font(FONT_BOLD, 62)
b9_txt = "DAY 1  •  NO POWER"
b9 = d9.textbbox((0, 0), b9_txt, font=f_b9)
bw9, bh9 = b9[2] - b9[0], b9[3] - b9[1]
bx0 = (1080 - bw9) // 2 - 42
by0 = 96
bx1 = bx0 + bw9 + 84
by1 = by0 + bh9 + 36
d9.rounded_rectangle([bx0 + 8, by0 + 10, bx1 + 8, by1 + 10], radius=22, fill=(0, 0, 0, 220))
d9.rounded_rectangle([bx0, by0, bx1, by1], radius=22, fill=(215, 28, 36, 255), outline=(255, 255, 255, 255), width=6)
d9.text(((1080 - bw9) // 2 - b9[0], by0 + 16 - b9[1]), b9_txt, font=f_b9, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))

f_m9 = load_font(FONT_BOLD, 168)
m9_txt = "-40°C FREEZE"
while d9.textbbox((0, 0), m9_txt, font=f_m9)[2] > 990:
    f_m9 = load_font(FONT_BOLD, f_m9.size - 6)
m9 = d9.textbbox((0, 0), m9_txt, font=f_m9)
mw9, mh9 = m9[2] - m9[0], m9[3] - m9[1]
mx9 = (1080 - mw9) // 2 - m9[0]
my9 = by1 + 28 - m9[1]
d9.text((mx9 + 10, my9 + 12), m9_txt, font=f_m9, fill=(0, 0, 0, 235), stroke_width=12, stroke_fill=(0, 0, 0, 235))
p1 = "-40°C "
p1w = d9.textbbox((0, 0), p1, font=f_m9)[2]
d9.text((mx9, my9), p1, font=f_m9, fill=(255, 226, 0, 255), stroke_width=12, stroke_fill=(0, 0, 0, 255))
d9.text((mx9 + p1w, my9), "FREEZE", font=f_m9, fill=(255, 255, 255, 255), stroke_width=12, stroke_fill=(0, 0, 0, 255))

f_s9 = load_font(FONT_BOLD, 74)
s9_txt = "30-DAY SURVIVAL LOG"
s9 = d9.textbbox((0, 0), s9_txt, font=f_s9)
sw9, sh9 = s9[2] - s9[0], s9[3] - s9[1]
sy0 = by1 + 28 + mh9 + 34
rx0 = (1080 - sw9) // 2 - 36
rx1 = (1080 + sw9) // 2 + 36
ry1 = sy0 + sh9 + 30
d9.rounded_rectangle([rx0 + 6, sy0 + 8, rx1 + 6, ry1 + 8], radius=20, fill=(0, 0, 0, 220))
d9.rounded_rectangle([rx0, sy0, rx1, ry1], radius=20, fill=(255, 222, 0, 255), outline=(0, 0, 0, 255), width=7)
d9.text(((1080 - sw9) // 2 - s9[0], sy0 + 13 - s9[1]), s9_txt, font=f_s9, fill=(14, 16, 22, 255))

c9.convert("RGB").save(OUT / "ep01_vertical_cover_1080x1920.jpg", "JPEG", quality=94)
print("ALL BRAND KIT ASSETS GENERATED IN:", OUT)
