"""Rockall close-up plate: the rock is only ~25 x 31 m, so it is drawn procedurally at ~0.1 m/px (a plate of its own)."""
import sys, json, math, numpy as np, cv2
sys.path.insert(0, '../../engine/geo'); from proj import merc, PlateMeta
from scipy.ndimage import gaussian_filter
NAME = sys.argv[1] if len(sys.argv) > 1 else 'rockc'; HALF = float(sys.argv[2]) if len(sys.argv) > 2 else 240.0; W = int(sys.argv[3]) if len(sys.argv) > 3 else 4800
C0 = (-13.6886, 57.5967)
x0, y1 = merc(C0[0] - .0035, C0[1] - .002); x1, y0 = merc(C0[0] + .0035, C0[1] + .002)
# pick a square-ish bbox: 480 m wide
lon_half = HALF / (111320 * math.cos(math.radians(C0[1]))); lat_half = HALF / 110574
bb = [C0[0] - lon_half, C0[1] - lat_half, C0[0] + lon_half, C0[1] + lat_half]
meta = PlateMeta({'name': NAME, 'bbox': bb, 'width': W, 'height': W, 'proj': 'mercator'}); H = W; mpp = meta.km_per_px() * 1000; print('m/px', mpp)
rng = np.random.default_rng(11)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = meta.xy(*C0); dx = (xx - cx) * mpp; dy = (yy - cy) * mpp  # metres, +x east, +y south
def fbm(sz, octs=5):
    out = np.zeros((H, W), np.float32); amp = 1.0; tot = 0
    for o in range(octs):
        n = max(4, int(sz * 2 ** o)); g = rng.standard_normal((n, n)).astype(np.float32); out += amp * cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC); tot += amp; amp *= .5
    out /= tot; return (out - out.min()) / (out.max() - out.min())
# --- rock outline (25 x 31 m, a little taller N-S)
th = np.arctan2(dy, dx); r = np.hypot(dx / 12.5, dy / 15.5)
wob = 1 + .10 * np.sin(3 * th + 1.1) + .06 * np.sin(5 * th + 2.3) + .035 * np.sin(9 * th + .4)
R = r / wob; land = R < 1.0
hgt = np.clip(1 - R ** 2.2, 0, 1) ** .55 * 17.0 * (.82 + .35 * fbm(40, 4))   # dome up to ~17 m with craggy noise
hgt = np.where(land, hgt, 0)
# Hall's Ledge: a flat shelf on the west flank (~4 m above the sea)
ledge = (np.hypot((dx + 9.2) / 3.6, (dy - 2.0) / 2.4) < 1.0) & (R > .55) & (R < 1.12); land = land | ledge; hgt = np.where(ledge, np.maximum(hgt, 4.0), hgt)
hs_g = gaussian_filter(hgt, 1.0)
# shading: light from NW
gy, gx = np.gradient(hs_g, mpp); shade = np.clip(.5 + (-gx * -.6 + -gy * -.8) * .09 * -1 + .0, 0, 1); lx, ly, lz = -.55, -.65, .52
nx, ny = -gx * 1.4, -gy * 1.4; nz = np.ones_like(nx); nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2); lam = np.clip((nx * lx + ny * ly + nz * lz) / nn, 0, 1)
# colours
gran = np.array([128, 120, 112], np.float32); dark = np.array([74, 70, 68], np.float32); guano = np.array([226, 224, 214], np.float32)
tex = fbm(260, 5); crag = fbm(60, 4)
rock = gran * (.65 + .6 * tex[..., None]) ; rock = rock * (.8 + .4 * crag[..., None])
top = np.clip((hgt - 10) / 6.0, 0, 1) * (.55 + .5 * fbm(60, 4)); rock = rock * (1 - top[..., None] * .75) + guano * top[..., None] * .75
wet = np.clip(1 - hgt / 4.0, 0, 1)[..., None] * land[..., None]; rock = rock * (1 - wet * .45) + dark * wet * .45
slope = np.clip(np.hypot(gx, gy) * 1.1, 0, 1)[..., None]; ridge = (1 - np.abs(2 * fbm(90, 4) - 1)) ** 6
rock = rock * (1 - slope * .25) * (1 - ridge[..., None] * .22)
rock = rock * (.55 + .95 * (lam[..., None] ** 1.1)) * 1.12
# sea
dist = np.hypot(dx, dy) - 14.0; dsea = np.clip(dist, 0, None)
sand = np.exp(-dsea / 32.0); depth_t = np.clip(1 - sand * .72, 0, 1)
shallow = np.array([34, 98, 130], np.float32); deepc = np.array([14, 46, 88], np.float32)
sea = shallow * (1 - depth_t[..., None]) + deepc * depth_t[..., None]
# reef-ish rings and soft submerged shelf shadow
shelf = np.exp(-(np.maximum(0, np.hypot(dx / 1.0, dy / 1.15) - 12.0)) / 7.0) * (~land)
sea = sea * (1 - .0) + np.array([70, 160, 176], np.float32) * (shelf[..., None] * .35)
# surf foam ring hugging the shore + a few stripes
edge = gaussian_filter(land.astype(np.float32), 2.0); foam = np.clip(1 - np.abs(edge - .35) * 2.2, 0, 1) * (1 - land) * (.6 + .5 * fbm(220, 4)) * np.clip(edge * 10, 0, 1)
img = np.where(land[..., None], rock, sea)
rim = np.clip(gaussian_filter(land.astype(np.float32), 4.0) * 1.5, 0, 1) * (1 - land); img = img + rim[..., None] * np.array([40, 60, 66], np.float32) * .0
img = img + foam[..., None] * np.array([210, 232, 236], np.float32) * .85
img = np.clip(img, 0, 255)
# vignette to deep colour at the plate edge so the frame edge never shows a seam
ew = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy]) / (.06 * W); ew = np.clip(ew, 0, 1); ew = ew * ew * (3 - 2 * ew); deep = np.array([14, 46, 88], np.float32)
img = (img * ew[..., None] + deep * (1 - ew[..., None])).astype(np.uint8)
import os; os.makedirs('plates', exist_ok=True)
cv2.imwrite(f'plates/{NAME}.png', cv2.cvtColor(img, cv2.COLOR_RGB2BGR)); cv2.imwrite(f'plates/{NAME}_land.png', (land * 255).astype(np.uint8))
d = {k: getattr(meta, k) for k in ('name', 'bbox', 'width', 'height', 'proj')}; d.update(tier='synthetic', km_px=meta.km_per_px(), deep=[float(v) for v in deep], biome='rock', water='cold'); json.dump(d, open(f'plates/{NAME}.json', 'w'))
json.dump([], open(f'plates/{NAME}_regions.json', 'w')); json.dump([], open(f'plates/{NAME}_borders.json', 'w'))
cv2.imwrite('/tmp/claude-0/rockc_s.jpg', cv2.resize(cv2.cvtColor(img[1900:2900, 1900:2900], cv2.COLOR_RGB2BGR), (800, 800)))
print('ok')
