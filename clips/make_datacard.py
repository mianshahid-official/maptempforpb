"""Render 4-second 16:9 (1920x1080 @ 30fps) flat data-card animation using GeoStory's Inter fonts and easing."""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PACK = r"d:\AntiGravity\map test\GeoStory-Pack"
FONTS = os.path.join(PACK, "engine", "geostory", "fonts")
OUT_MP4 = r"d:\AntiGravity\map test\waschbaer_jagdstrecke_4s.mp4"

W, H = 1920, 1080
FPS = 30
DUR = 4.0
N = int(FPS * DUR)

# GeoStory bundled Inter fonts
F_TITLE = ImageFont.truetype(os.path.join(FONTS, "Inter-SemiBold.otf"), 54)
F_NUM_L = ImageFont.truetype(os.path.join(FONTS, "Inter-Bold.otf"), 62)
F_NUM_S = ImageFont.truetype(os.path.join(FONTS, "Inter-SemiBold.otf"), 48)
F_SRC   = ImageFont.truetype(os.path.join(FONTS, "Inter-Medium.otf"), 26)

# Palette: flat dark navy background, crisp ivory title, muted grey bar, warm gold bar
BG     = (12, 20, 38)
IVORY  = (244, 246, 250)
MUTED  = (146, 158, 178)
GREY_B = (132, 144, 162)
GOLD_B = (238, 186, 62)
BASE_C = (72, 88, 114)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def seg(t, t0, t1): return clamp((t - t0) / max(1e-6, t1 - t0))
def smoothstep(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_out_cubic(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_out_quart(x): x = clamp(x); return 1 - (1 - x) ** 4
def fmt_de(n): return f"{int(round(n)):,}".replace(",", ".")

def draw_centered_text(draw, text, font, cx, cy, rgb, alpha=1.0, scale=1.0, base_img=None):
    if alpha <= 0.005:
        return
    a = int(round(clamp(alpha) * 255))
    if abs(scale - 1.0) < 0.002 or base_img is None:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        x = cx - tw / 2 - bbox[0]
        y = cy - th / 2 - bbox[1]
        draw.text((x, y), text, font=font, fill=(rgb[0], rgb[1], rgb[2], a))
    else:
        # Render to temp layer for crisp subtle scale pop
        bbox = draw.textbbox((0, 0), text, font=font)
        pad = 24
        tw, th = bbox[2] - bbox[0] + pad * 2, bbox[3] - bbox[1] + pad * 2
        tmp = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        td.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=(rgb[0], rgb[1], rgb[2], a))
        sw, sh = max(1, int(round(tw * scale))), max(1, int(round(th * scale)))
        tmp = tmp.resize((sw, sh), Image.Resampling.LANCZOS)
        base_img.alpha_composite(tmp, (int(round(cx - sw / 2)), int(round(cy - sh / 2))))

# Layout geometry (strictly flat, symmetric, generous margins)
BASELINE_Y = 825
MAX_BAR_H  = 490  # tall gold bar = 284.220
SMALL_VAL  = 21000
TALL_VAL   = 284220
SMALL_H    = max(38, int(round(MAX_BAR_H * (SMALL_VAL / TALL_VAL))))  # exact proportional (~38 px)
BAR_W      = 240
LEFT_CX    = 690
RIGHT_CX   = 1230

cmd = [
    "ffmpeg", "-y", "-v", "error",
    "-f", "rawvideo", "-vcodec", "rawvideo",
    "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
    "-i", "-",
    "-c:v", "libx264", "-preset", "slow", "-crf", "15",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
    OUT_MP4
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

for i in range(N):
    t = i / FPS
    img = Image.new("RGBA", (W, H), (*BG, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    # 1. Title fades in first (0.15s -> 0.55s)
    a_title = smoothstep(seg(t, 0.15, 0.55))
    draw_centered_text(draw, "Waschbär: Jagdstrecke in Deutschland", F_TITLE, W / 2, 148, IVORY, a_title)

    # Crisp flat baseline (fades in with title)
    a_base = smoothstep(seg(t, 0.25, 0.60))
    if a_base > 0.01:
        draw.rectangle([380, BASELINE_Y, 1540, BASELINE_Y + 3], fill=(*BASE_C, int(255 * a_base)))

    # 2. Small grey bar grows smoothly (0.55s -> 1.35s) + 21.000 counts up above it
    p_small = ease_out_cubic(seg(t, 0.55, 1.35))
    if p_small > 0.0:
        h1 = max(2, int(round(SMALL_H * p_small)))
        x0 = LEFT_CX - BAR_W // 2
        draw.rectangle([x0, BASELINE_Y - h1, x0 + BAR_W, BASELINE_Y], fill=(*GREY_B, 255))
        val1 = SMALL_VAL * p_small
        a_n1 = smoothstep(seg(t, 0.55, 0.72))
        draw_centered_text(draw, fmt_de(val1), F_NUM_S, LEFT_CX, BASELINE_Y - h1 - 44, IVORY, a_n1)

    # Beat: 1.35s -> 1.65s

    # 3. Tall gold bar rises fast & high (1.65s -> 2.65s) + 284.220 counts up, subtle scale pop on landing
    p_tall = ease_out_quart(seg(t, 1.65, 2.65))
    if p_tall > 0.0:
        h2 = max(2, int(round(MAX_BAR_H * p_tall)))
        x0 = RIGHT_CX - BAR_W // 2
        draw.rectangle([x0, BASELINE_Y - h2, x0 + BAR_W, BASELINE_Y], fill=(*GOLD_B, 255))
        val2 = TALL_VAL * p_tall
        a_n2 = smoothstep(seg(t, 1.65, 1.80))
        # Subtle scale pop at landing (2.60s -> 2.95s)
        pop_u = seg(t, 2.60, 2.98)
        scale_pop = 1.0 + 0.11 * math.sin(math.pi * pop_u) * math.exp(-pop_u * 2.2) if 0.0 < pop_u < 1.0 else 1.0
        draw_centered_text(draw, fmt_de(val2), F_NUM_L, RIGHT_CX, BASELINE_Y - h2 - 52, GOLD_B, a_n2, scale=scale_pop, base_img=img)

    # 4. Source line fades in last at the bottom (2.88s -> 3.32s)
    a_src = smoothstep(seg(t, 2.88, 3.32))
    draw_centered_text(draw, "Quelle: Deutscher Jagdverband, Jagdjahr 2024/25", F_SRC, W / 2, 955, MUTED, a_src)

    rgb = img.convert("RGB")
    proc.stdin.write(rgb.tobytes())

proc.stdin.close()
proc.wait()
sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"Rendered {OUT_MP4}: {sz:.2f} MB ({N} frames, {W}x{H} @ {FPS}fps)")
