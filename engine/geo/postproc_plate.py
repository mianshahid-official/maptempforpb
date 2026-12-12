"""postproc_plate.py <plate name> : adds field/forest patchwork + the Vistula to a land plate so flat plains do not look like a plain colour wash."""
import sys, json, cv2, numpy as np
sys.path.insert(0, '../../engine/geo'); from proj import PlateMeta
name = sys.argv[1]; m = PlateMeta(json.load(open(f'plates/{name}.json'))); import os, shutil
raw = f'plates/{name}_raw.png'
if not os.path.exists(raw): shutil.copy(f'plates/{name}.png', raw)
img = cv2.imread(raw).astype(np.float32); land = cv2.imread(f'plates/{name}_land.png', 0) > 127; H, W = img.shape[:2]; kpp = m.km_per_px(); rng = np.random.default_rng(4)
def noise(cell_px):
    n = (max(2, int(H / cell_px)), max(2, int(W / cell_px))); g = rng.random(n).astype(np.float32); return cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)
def noise_s(cell_px): g = noise(cell_px); return cv2.GaussianBlur(g, (0, 0), max(1, cell_px * .15))
field = cv2.GaussianBlur(noise(max(4, .6 / kpp)), (0, 0), 1.0); forest = noise_s(max(10, 4.5 / kpp)); big = noise_s(max(30, 40.0 / kpp))   # fields ~0.5 km, forest blocks ~3 km, regions ~25 km
green = np.array([88, 128, 62], np.float32); gold = np.array([150, 138, 78], np.float32); dark = np.array([40, 78, 48], np.float32)
patch = green[None, None] * (1 - field[..., None]) + gold[None, None] * field[..., None]                                  # crop mosaic (BGR order irrelevant: symmetric blend below)
patch = patch * (1 - .5 * np.clip((forest - .66) * 6, 0, 1)[..., None]) + dark * (.5 * np.clip((forest - .66) * 6, 0, 1)[..., None])  # forest blocks
tone = (.9 + .2 * big)[..., None]
mix = .55 if kpp < .1 else .32
rgb = img[..., ::-1]   # BGR->RGB
new = rgb * (1 - mix) + patch * tone * mix
img_out = np.where(land[..., None], new, rgb)[..., ::-1]
V = [(19.0,49.75),(19.9,50.05),(21.0,50.3),(21.8,50.7),(21.85,51.2),(21.2,51.9),(21.05,52.23),(20.3,52.5),(19.7,52.55),(19.0,52.7),(18.6,53.0),(18.8,53.4),(18.9,54.0),(18.9,54.35)]
def catmull(P, n=14):
    P = np.array(P, np.float64); P = np.vstack([P[0], P, P[-1]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return np.array(out)
V = catmull(V)
pts = np.array([m.xy(a, b) for a, b in V], np.float32); lay = np.zeros((H, W), np.float32); wpx = max(2, int(.5 / kpp))
cv2.polylines(lay, [np.round(pts * 16).astype(np.int32)], False, 1.0, wpx, cv2.LINE_AA, shift=4)
lay = cv2.GaussianBlur(lay, (0, 0), max(.6, wpx * .25)); wat = np.array([120, 92, 64], np.float32)  # BGR river colour
img_out = img_out * (1 - lay[..., None] * .85) + wat * lay[..., None] * .85
bank = cv2.GaussianBlur(lay, (0, 0), max(1.5, wpx * .9)); img_out = img_out * (1 - bank[..., None] * .18)
cv2.imwrite(f'plates/{name}.png', np.clip(img_out, 0, 255).astype(np.uint8)); print('postproc ok', name, 'kpp', round(kpp, 3))
