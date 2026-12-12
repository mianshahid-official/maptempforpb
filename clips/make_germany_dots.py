"""Render 4-second 16:9 (1920x1080 @ 30fps) flat Germany dot-spread map animation.
Real Natural Earth Germany border, two origin pulses, ~720 gold dots appearing in a wave
(never flying/streaking), denser in the center, reaching every border, holding final frame.
"""
import json, math, os, subprocess
import cv2
import numpy as np

GEO_PATH = r"d:\AntiGravity\map test\GeoStory-Pack\engine\geo\data\countries.geojson"
OUT_MP4  = r"d:\AntiGravity\map test\germany_dots_4s.mp4"

W, H = 1920, 1080
FPS = 30
DUR = 4.0
N = int(FPS * DUR)

# Colours (BGR for OpenCV)
BG_BGR      = (36, 19, 11)     # #0B1324 dark navy
LAND_BGR    = (50, 29, 16)     # #101D32 subtle slate navy fill
BORDER_BGR  = (132, 94, 62)    # #3E5E84 crisp slim border
GOLD_BGR    = (58, 192, 245)   # #F5C03A warm gold
GOLD_HI_BGR = (145, 228, 255)  # #FFE491 bright gold core

# Load exact Germany polygons from Natural Earth
gj = json.load(open(GEO_PATH, encoding="utf-8"))
de_feat = next(f for f in gj["features"] if f.get("properties", {}).get("name") == "Germany")
geom = de_feat["geometry"]
polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]

# Web Mercator projection helpers
def merc(lon, lat):
    lat = max(-85.0, min(85.0, lat))
    return math.radians(lon), math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))

all_pts = [merc(p[0], p[1]) for poly in polys for p in poly[0]]
xs = [p[0] for p in all_pts]
ys = [p[1] for p in all_pts]
min_x, max_x = min(xs), max(xs)
min_y, max_y = min(ys), max(ys)

# Fit Germany centered with generous breathing room (82% of frame height)
fit_h = H * 0.80
scale = fit_h / (max_y - min_y)
cx_m = (min_x + max_x) / 2
cy_m = (min_y + max_y) / 2

def to_px(lon, lat):
    mx, my = merc(lon, lat)
    px = W / 2 + (mx - cx_m) * scale
    py = H / 2 - (my - cy_m) * scale
    return px, py

# Build high-resolution supersampled (2x) base map & crisp land mask
S = 2
mask_hr = np.zeros((H * S, W * S), dtype=np.uint8)
rings_hr = []
for poly in polys:
    pts_outer = np.array([[to_px(lon, lat)[0] * S, to_px(lon, lat)[1] * S] for lon, lat in poly[0]], dtype=np.int32)
    rings_hr.append(pts_outer)
    cv2.fillPoly(mask_hr, [pts_outer], 255)
    for hole in poly[1:]:
        pts_hole = np.array([[to_px(lon, lat)[0] * S, to_px(lon, lat)[1] * S] for lon, lat in hole], dtype=np.int32)
        cv2.fillPoly(mask_hr, [pts_hole], 0)

# Create static base canvas (BG + subtle fill + crisp slim outline)
base_hr = np.zeros((H * S, W * S, 3), dtype=np.uint8)
base_hr[:] = BG_BGR
base_hr[mask_hr > 127] = LAND_BGR
for pts in rings_hr:
    cv2.polylines(base_hr, [pts], True, BORDER_BGR, thickness=3, lineType=cv2.LINE_AA)
base = cv2.resize(base_hr, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)

# Downsampled mask for dot placement inside Germany
mask = cv2.resize(mask_hr, (W, H), interpolation=cv2.INTER_AREA) > 127
# Signed distance inside border (for center-denser weighting + border coverage)
dist_in = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5)
max_din = float(dist_in.max())

# Two historical raccoon origin dots inside Germany (Hesse/Edersee & Brandenburg/Schorfheide)
orig1 = to_px(9.05, 51.18)
orig2 = to_px(13.64, 52.95)
origins = [orig1, orig2]

# Generate ~740 gold dots inside Germany:
# - Dense core near center & around origins
# - Guaranteed coverage reaching every outer border/corner!
rng = np.random.default_rng(17)
dots = []  # (x, y, radius, appear_t, brightness)

ys_in, xs_in = np.where(mask)
n_total = len(xs_in)

def add_dot(x, y, min_dist):
    for dx0, dy0, _, _, _ in dots:
        if (x - dx0) ** 2 + (y - dy0) ** 2 < min_dist ** 2:
            return False
    return True

# 1. Core/center-dense layer (~440 dots)
tries = 0
while len(dots) < 440 and tries < 30000:
    tries += 1
    idx = rng.integers(0, n_total)
    x, y = float(xs_in[idx]), float(ys_in[idx])
    d_norm = dist_in[int(y), int(x)] / max_din
    # Higher probability in interior/center
    if rng.random() > (0.28 + 0.72 * (d_norm ** 0.7)):
        continue
    min_sp = 10.5 + (1.0 - d_norm) * 7.5
    if add_dot(x, y, min_sp):
        r = rng.uniform(3.2, 5.2)
        dots.append([x, y, r, 0.0, rng.uniform(0.82, 1.0)])

# 2. Border-reaching layer (~300 dots, explicitly reaching every edge/coast/tip)
border_mask = mask & (dist_in <= max_din * 0.48)
by_in, bx_in = np.where(border_mask)
nb = len(bx_in)
tries = 0
while len(dots) < 740 and tries < 40000:
    tries += 1
    idx = rng.integers(0, nb)
    x, y = float(bx_in[idx]), float(by_in[idx])
    min_sp = 12.5
    if add_dot(x, y, min_sp):
        r = rng.uniform(2.8, 4.6)
        dots.append([x, y, r, 0.0, rng.uniform(0.75, 0.98)])

# Compute wave arrival time from nearest of the 2 origins
dists = [min(math.hypot(d[0] - o[0], d[1] - o[1]) for o in origins) for d in dots]
max_wave = max(dists)
T_START = 0.58   # wave starts right after origins pulse
T_END   = 3.42   # all borders reached by 3.42s, holding final frame until 4.0s
for d, dist in zip(dots, dists):
    frac = dist / max_wave
    jitter = rng.uniform(-0.06, 0.06)
    d[3] = max(T_START, min(T_END, T_START + (T_END - T_START) * (frac ** 0.92) + jitter))

# Precompute a soft glow kernel stamp function
def draw_glow_dot(canvas, x, y, r, color, alpha, glow_mul=1.0):
    if alpha <= 0.005:
        return
    a = min(1.0, alpha)
    # Soft glow halo
    gr = int(max(4, round(r * 2.8 * glow_mul)))
    x0, y0 = max(0, int(x - gr)), max(0, int(y - gr))
    x1, y1 = min(W, int(x + gr + 1)), min(H, int(y + gr + 1))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dd = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    sigma = max(1.2, r * 1.15 * glow_mul)
    halo = np.exp(-(dd ** 2) / (2.0 * sigma * sigma)) * 0.42 * a
    for c in range(3):
        canvas[y0:y1, x0:x1, c] = np.clip(canvas[y0:y1, x0:x1, c] + color[c] * halo, 0, 255)
    # Crisp solid flat dot core (anti-aliased via subpixel shift)
    roi_ov = canvas[y0:y1, x0:x1].copy()
    cv2.circle(roi_ov, (int(round((x - x0) * 16)), int(round((y - y0) * 16))),
               int(round(r * 16)), color, -1, cv2.LINE_AA, shift=4)
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1.0 - a) + roi_ov * a

def draw_origin_pulse(canvas, ox, oy, t):
    # Origin dots visible right from t=0.05s
    fade_in = min(1.0, max(0.0, t / 0.18))
    if fade_in <= 0:
        return
    # Single clean expanding pulse ring during 0.15s -> 0.78s
    if 0.15 <= t <= 0.85:
        u = (t - 0.15) / 0.70
        ease = 1 - (1 - u) ** 3
        rad = 11.0 + 48.0 * ease
        ring_a = (1.0 - u) ** 1.6 * 0.85
        ov = canvas.copy()
        cv2.circle(ov, (int(round(ox)), int(round(oy))), int(round(rad)), GOLD_HI_BGR, 2, cv2.LINE_AA)
        canvas[:] = canvas * (1.0 - ring_a) + ov * ring_a
    # Subtle breathing scale during pulse
    pulse_s = 1.0 + 0.28 * math.exp(-((t - 0.30) / 0.13) ** 2)
    draw_glow_dot(canvas, ox, oy, 9.5 * pulse_s, GOLD_BGR, fade_in, glow_mul=1.55)
    draw_glow_dot(canvas, ox, oy, 4.8 * pulse_s, GOLD_HI_BGR, fade_in, glow_mul=0.8)

# Encode via ffmpeg stdin
cmd = [
    "ffmpeg", "-y", "-v", "error",
    "-f", "rawvideo", "-vcodec", "rawvideo",
    "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
    "-i", "-",
    "-c:v", "libx264", "-preset", "slow", "-crf", "15",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
    OUT_MP4
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

for i in range(N):
    t = i / FPS
    frame = base.copy()

    # Draw wave dots (appear smoothly in place — never fly or streak)
    for x, y, r, ta, bri in dots:
        if t < ta:
            continue
        u = min(1.0, (t - ta) / 0.22)
        ease = 1 - (1 - u) ** 2.5
        col = tuple(int(c * bri) for c in GOLD_BGR)
        # Subtle brief pop when appearing
        r_now = r * (0.65 + 0.35 * ease)
        draw_glow_dot(frame, x, y, r_now, col, ease, glow_mul=0.95)

    # Draw the two glowing origin dots on top
    for ox, oy in origins:
        draw_origin_pulse(frame, ox, oy, t)

    proc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())

proc.stdin.close()
proc.wait()
sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
print(f"Rendered {OUT_MP4}: {sz:.2f} MB ({N} frames, {len(dots)} dots, {W}x{H} @ {FPS}fps)")
