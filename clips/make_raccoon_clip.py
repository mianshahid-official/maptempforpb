import math, os, shutil, subprocess
import cv2
import numpy as np

SRC = r"C:\Users\Shahid\.gemini\antigravity\brain\717c05b8-cad9-491a-907e-9c42419dae4f\raccoon_dusk_1797101936062.jpg"
DST_IMG = r"d:\AntiGravity\map test\raccoon_dusk.jpg"
OUT_MP4 = r"d:\AntiGravity\map test\raccoon_dusk_4s.mp4"

shutil.copy2(SRC, DST_IMG)
img = cv2.imread(DST_IMG)
h0, w0 = img.shape[:2]
print(f"Loaded keyframe: {w0}x{h0}")

# Upscale gently to working resolution >= 2160x1215 for crisp push-in subpixel sampling
W_OUT, H_OUT = 1920, 1080
FPS = 30
DUR = 4.0
N = int(FPS * DUR)

WORK_W, WORK_H = 2240, 1260
base = cv2.resize(img, (WORK_W, WORK_H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)

# Detect warm glowing bokeh windows in the background (upper-right / upper-center, excluding raccoon/roof)
hsv = cv2.cvtColor(base.astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
warm_mask = ((hsv[:, :, 0] >= 8) & (hsv[:, :, 0] <= 32) & (hsv[:, :, 1] > 75) & (hsv[:, :, 2] > 140)).astype(np.float32)
# Exclude foreground raccoon/roof zone (lower portion and center-left subject)
yy, xx = np.mgrid[0:WORK_H, 0:WORK_W].astype(np.float32)
yn = yy / WORK_H
xn = xx / WORK_W
bg_only = ((yn < 0.72) & ~((xn > 0.14) & (xn < 0.66) & (yn > 0.30))).astype(np.float32)
win_mask = cv2.GaussianBlur(warm_mask * bg_only, (25, 25), 9.0)

# Precompute smooth coordinate grids for subtle ear-twitch & chest breathing
# Raccoon ears approx (in normalized coords of this image):
# left ear ~ (0.515, 0.348), right ear ~ (0.625, 0.365)
ear_l = np.exp(-(((xn - 0.518) / 0.022) ** 2 + ((yn - 0.352) / 0.028) ** 2))
ear_r = np.exp(-(((xn - 0.622) / 0.022) ** 2 + ((yn - 0.368) / 0.028) ** 2))
# Gentle breathing on back/ribcage ~ (0.37, 0.50)
breath_m = np.exp(-(((xn - 0.37) / 0.12) ** 2 + ((yn - 0.51) / 0.11) ** 2))
# Whisker breeze ~ (0.56, 0.455)
whisk_m = np.exp(-(((xn - 0.565) / 0.065) ** 2 + ((yn - 0.46) / 0.042) ** 2))

rng = np.random.default_rng(42)

cmd = [
    'ffmpeg', '-y', '-v', 'error',
    '-f', 'rawvideo', '-vcodec', 'rawvideo',
    '-pix_fmt', 'bgr24', '-s', f'{W_OUT}x{H_OUT}', '-r', str(FPS),
    '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '15',
    '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
    OUT_MP4
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

for i in range(N):
    t = i / FPS
    u = i / max(1, N - 1)
    # Very slow eased push-in (1.00 -> 1.045)
    e = u * u * (3 - 2 * u)
    zoom = 1.00 + 0.045 * e

    # Subtle handheld documentary breathing drift (few pixels)
    dx_cam = 2.8 * math.sin(2 * math.pi * 0.28 * t + 0.4) + 1.2 * math.sin(2 * math.pi * 0.63 * t)
    dy_cam = 2.1 * math.sin(2 * math.pi * 0.35 * t + 1.1) + 0.9 * math.cos(2 * math.pi * 0.52 * t)

    # Single natural ear twitch around t = 1.95s..2.30s
    twitch = math.exp(-((t - 2.08) / 0.09) ** 2) * math.sin((t - 1.92) * 32.0) * 0.55 if 1.85 < t < 2.38 else 0.0
    # Subtle continuous breathing & whisker breeze
    breath = math.sin(2 * math.pi * 0.32 * t) * 1.4
    breeze = math.sin(2 * math.pi * 1.1 * t) * 0.9 + 0.45 * math.sin(2 * math.pi * 2.3 * t)

    # Local displacement field (very small, keeps paws 100% locked!)
    map_x = xx + ear_l * (-twitch * 2.6) + ear_r * (twitch * 2.1) + whisk_m * (breeze * 0.85)
    map_y = yy + ear_l * (abs(twitch) * 1.8) + ear_r * (abs(twitch) * 1.5) + breath_m * (-breath * 1.1)

    warped = cv2.remap(base, map_x.astype(np.float32), map_y.astype(np.float32),
                       interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

    # Gentle flickering of warm dusk window lights
    flick = 0.08 * math.sin(2 * math.pi * 1.3 * t) + 0.05 * math.sin(2 * math.pi * 2.9 * t + 0.7)
    warped[:, :, 2] = np.clip(warped[:, :, 2] * (1.0 + flick * win_mask), 0, 255)
    warped[:, :, 1] = np.clip(warped[:, :, 1] * (1.0 + flick * 0.7 * win_mask), 0, 255)

    # Crop window for slow push-in toward raccoon face (center ~ 0.54, 0.49)
    crop_w = WORK_W / zoom
    crop_h = WORK_H / zoom
    cx = WORK_W * (0.50 + 0.035 * e) + dx_cam
    cy = WORK_H * (0.50 - 0.010 * e) + dy_cam
    x0 = np.clip(cx - crop_w / 2, 0, WORK_W - crop_w)
    y0 = np.clip(cy - crop_h / 2, 0, WORK_H - crop_h)

    M = np.float32([
        [W_OUT / crop_w, 0, -x0 * (W_OUT / crop_w)],
        [0, H_OUT / crop_h, -y0 * (H_OUT / crop_h)]
    ])
    frame = cv2.warpAffine(warped, M, (W_OUT, H_OUT), flags=cv2.INTER_CUBIC)

    # Subtle cinematic 35mm film grain
    grain = rng.normal(0.0, 1.35, (H_OUT, W_OUT, 1)).astype(np.float32)
    frame = np.clip(frame + grain, 0, 255).astype(np.uint8)

    proc.stdin.write(frame.tobytes())

proc.stdin.close()
proc.wait()
sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"Rendered {OUT_MP4}: {sz:.2f} MB ({N} frames, {W_OUT}x{H_OUT} @ {FPS}fps)")
