"""scene.py - spec interpreter: map shots (real geography), env shots (3D plates + 2D characters), overlays, transitions."""
import os, sys, json, math
import numpy as np, cv2
from . import core as C
from . import clouds as CL
from . import mapfx as MX
from .core import *
from .core import put_chip
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'geo'))
from proj import PlateMeta

class Workspace:
    def __init__(self, root): self.root = root; self.plates = os.path.join(root, 'plates'); self.envs = os.path.join(root, 'envs'); self.chars = os.path.join(root, 'characters'); self.assets = os.path.join(root, 'assets')

# ------------------------------------------------------------------ map plates
class MapPlate:
    cache = {}
    def __init__(self, ws, name):
        base = os.path.join(ws.plates, name); self.meta = PlateMeta(json.load(open(base + '.json'))); self.plate = Plate(base + '.png')
        self._land = os.path.join(ws.plates, name + '_land.png'); self.regions = json.load(open(base + '_regions.json')) if os.path.exists(base + '_regions.json') else []; self.borders = json.load(open(base + '_borders.json')) if os.path.exists(base + '_borders.json') else []
    @classmethod
    def get(cls, ws, name):
        if name not in cls.cache: cls.cache[name] = MapPlate(ws, name)
        return cls.cache[name]
    def land_plate(self):
        if not hasattr(self, '_lp'): self._lp = Plate(self._land)
        return self._lp
    def px(self, ll): return self.meta.xy(ll[0], ll[1])
    def pxs(self, lls): return np.array([self.meta.xy(a, b) for a, b in lls], np.float32)
    def region_rings(self, name):
        out = []
        for r in self.regions:
            if r['name'] and name.lower() in r['name'].lower():
                for poly in r['polygons']: out.append([self.pxs(ring) for ring in poly])
        return out
    def zoom_for_km(self, view_km, lat=None): return W / (view_km / self.meta.km_per_px(lat))

def cam_at(mp, keys, t, actors=None):
    """keys: t, lonlat|px|follow(actor id)+offset_km, view_km|zoom, rot, pitch, yaw, ease. >=3 keys => smooth spline (no stop-start), 2 keys => eased. Adds a tiny handheld drift."""
    ks = sorted(keys, key=lambda k: k['t'])
    def state(k):
        if 'follow' in k and actors and k['follow'] in actors:
            p = MX.actor_px(actors[k['follow']], t, mp, actors); off = k.get('offset_km', [0, 0]); kk = 1.0 / mp.meta.km_per_px(); c = (p[0] + off[0] * kk, p[1] + off[1] * kk)
        else: c = mp.px(k['lonlat']) if 'lonlat' in k else tuple(k['px'])
        s_ = mp.zoom_for_km(k['view_km']) if 'view_km' in k else k.get('zoom', .5)
        return np.array([c[0], c[1], math.log(s_), k.get('rot', 0.0), k.get('pitch', 0.0), k.get('yaw', 0.0)], np.float64)
    if t <= ks[0]['t']: v = state(ks[0])
    elif t >= ks[-1]['t']: v = state(ks[-1])
    else:
        for i in range(len(ks) - 1):
            a, b = ks[i], ks[i + 1]
            if a['t'] <= t <= b['t']:
                u = seg(t, a['t'], b['t']); va, vb = state(a), state(b)
                if len(ks) >= 3 and b.get('ease', 'spline') == 'spline':
                    dt = b['t'] - a['t']; pa = state(ks[i - 1]) if i > 0 else va; pb = state(ks[i + 2]) if i + 2 < len(ks) else vb
                    ta = (vb - pa) / ((b['t'] - (ks[i - 1]['t'] if i > 0 else a['t'])) or 1) * dt if i > 0 else np.zeros(6); tb = (pb - va) / (((ks[i + 2]['t'] if i + 2 < len(ks) else b['t']) - a['t']) or 1) * dt if i + 2 < len(ks) else np.zeros(6)
                    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2; v = h00 * va + h10 * ta + h01 * vb + h11 * tb
                else: p = EASE[b.get('ease', 'io') if b.get('ease', 'io') in EASE else 'io'](u); v = va * (1 - p) + vb * p
                break
    sh = 0.004 * (W / 1080.0)
    return Cam(v[0] + math.sin(t * 1.7) * 1.2 / max(1e-3, math.exp(v[2])), v[1] + math.sin(t * 1.3 + 1) * 1.0 / max(1e-3, math.exp(v[2])), math.exp(v[2]), v[3] + math.sin(t * .9) * .0025, v[4], v[5] + math.sin(t * .7 + 2) * .0025)

# ------------------------------------------------------------------ overlay layers (map space)
def L_region(img, cam, mp, d, t, ctx):
    rings = mp.region_rings(d['name']) if 'name' in d else [[mp.pxs(d['polygon'])]]
    col = tuple(d.get('color', [255, 196, 40])); l0, l1 = d.get('line', [d['t0'], d['t0'] + 1.0]); f0, f1 = d.get('fill', [d['t0'] + .4, d['t0'] + 1.6]); pl = EASE['io'](seg(t, l0, l1)); pf = EASE['io'](seg(t, f0, f1))
    allrings = [r for poly in rings for r in poly]
    if not allrings: return
    if pf > 0:
        m = poly_mask(cam, allrings); allpts = np.vstack(allrings); cen = cam.proj(*allpts.mean(axis=0)); R = max(np.hypot(*(cam.projp(allpts) - np.array(cen)).T)) * 1.15 + 40
        yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); rr = np.clip((pf * R - np.hypot(xx_ - cen[0], yy_ - cen[1])) / (160 * K), 0, 1) * m; c = np.array(col, np.float32); a = d.get('fill_a', .36)
        img[:] = img * (1 - a * rr[..., None]) + c * a * rr[..., None] + c * .2 * rr[..., None] * (.5 + .5 * math.sin(t * 5.5))
    if pl > 0:
        lens = [len(r) for r in allrings]; total = sum(lens); done = pl * total; lay = np.zeros((H, W, 3), np.float32); head = None
        for r in sorted(allrings, key=len, reverse=True):
            sp = cam.projp(np.vstack([r, r[:1]])); take = min(1.0, max(0.0, done / max(1, len(r)))); done = max(0, done - len(r)); pp = poly_partial(sp, take)
            if len(pp) >= 2: cv2.polylines(lay, [np.round(pp * 16).astype(np.int32)], False, col, int(d.get('width', 6) * K), cv2.LINE_AA, shift=4); head = pp[-1]
        add_layer(img, lay, 1.3, 1.0, 12 * K)
        if head is not None and pl < 1: star(img, head[0], head[1], 30 * K, 1, t * 4, (255, 255, 255))
def L_border(img, cam, mp, d, t, ctx):
    p = EASE['io'](seg(t, d['t0'], d.get('t1', d['t0'] + 1.5))); lines = [mp.pxs(l) for l in (d['lines'] if 'lines' in d else mp.borders)]; col = tuple(d.get('color', [255, 90, 90])); lay = np.zeros((H, W, 3), np.float32)
    for l in lines:
        sp = cam.projp(l); sp = poly_partial(sp, p)
        if len(sp) >= 2: lay += line_layer(sp, col, d.get('width', 4), d.get('dash', 22))
    add_layer(img, lay, 1.0, 1.0, 8)
def _route_pts(mp, d, cam):
    P = mp.pxs(d['points'])
    if 'via' in d and len(P) == 2:
        a, c, b = P[0], np.array(mp.px(d['via']), np.float32), P[1]; tt = np.linspace(0, 1, 120)[:, None]; P = (1 - tt) ** 2 * a + 2 * (1 - tt) * tt * c + tt ** 2 * b
    elif len(P) == 2 and d.get('curve', 0.18):  # bend into an arc
        a, b = P; mid = (a + b) / 2; n = np.array([-(b - a)[1], (b - a)[0]]); n /= np.linalg.norm(n) + 1e-9; k = d.get('curve', .18) * np.linalg.norm(b - a); c = mid + n * k
        tt = np.linspace(0, 1, 90)[:, None]; P = (1 - tt) ** 2 * a + 2 * (1 - tt) * tt * c + tt ** 2 * b
    return P
def L_route(img, cam, mp, d, t, ctx):
    P = _route_pts(mp, d, cam); pr = EASE['io'](seg(t, d['t0'], d['t1'])); col = tuple(d.get('color', [255, 255, 255]))
    if pr <= 0: return
    sp = cam.projp(P); lay = line_layer(poly_partial(sp, pr), col, d.get('width', 6) * K, d.get('dash', 24) * K); add_layer(img, lay, 1.2, 1.0, 10 * K)
    icon = d.get('icon', 'none'); pp = poly_partial(sp, pr)
    if icon in ('ship', 'plane') and len(pp) >= 2:
        a = pp[-1]; b0 = pp[max(0, len(pp) - 3)]; ang = math.atan2(a[1] - b0[1], a[0] - b0[0]) + math.pi / 2; k = min(len(P) - 1, int(pr * (len(P) - 1)))
        spr = ctx['ship'] if icon == 'ship' else ctx['plane']; px_len = max(30.0, cam.local_scale(*P[k]) * d.get('size_km', 12) / mp.meta.km_per_px()) if d.get('size_km') else d.get('size', 90); sc = px_len / max(spr.shape[:2])
        if icon == 'plane': blit(img, spr * np.array([0, 0, 0, .5], np.float32), a[0] + px_len * .35, a[1] + px_len * .45, sc, sc, ang)
        else: shadow(img, a[0] + 6, a[1] + 8, px_len * .12, px_len * .4, .4, 7)
        blit(img, spr, a[0], a[1], sc, sc, ang)
def L_arrow(img, cam, mp, d, t, ctx):  # thick animated flow arrow (invasion, trade flow, migration)
    P = _route_pts(mp, d, cam); pr = EASE['out'](seg(t, d['t0'], d['t1'])); col = tuple(d.get('color', [255, 80, 70]))
    if pr <= 0: return
    sp = poly_partial(cam.projp(P), pr); w = d.get('width', 26)
    if len(sp) >= 2:
        lay = line_layer(sp, col, w); add_layer(img, lay, 1.0, .9, 14)
        if pr > .08:
            e, q = sp[-1], sp[max(0, len(sp) - 6)]; v = e - q; v = v / (np.linalg.norm(v) + 1e-9); n = np.array([-v[1], v[0]]); tri = np.array([e + v * w * 1.2, e + n * w * 1.1, e - n * w * 1.1], np.int32); cv2.fillPoly(img, [tri], col, cv2.LINE_AA)
def L_marker(img, cam, mp, d, t, ctx):
    p = e_back(seg(t, d['t0'], d['t0'] + .3));
    if p <= 0: return
    x, y = cam.proj(*mp.px(d['lonlat'])); col = tuple(d.get('color', [255, 40, 40])); pul = .5 + .5 * math.sin((t - d['t0']) * 6); lay = np.zeros((H, W, 3), np.float32); cv2.circle(lay, (int(x), int(y)), int(d.get('r', 11) * p), col, -1, cv2.LINE_AA); add_layer(img, lay, 2.2 + pul, 1.0, 20)
    ph = ((t - d['t0']) * 1.2) % 1; lay = np.zeros((H, W, 3), np.float32); cv2.circle(lay, (int(x), int(y)), int(26 + 40 * ph), [c * (1 - ph) * .9 for c in col], 3, cv2.LINE_AA); add_layer(img, lay, .8, 1.0, 8)
    if d.get('label'): put_text(img, d['label'], x, y - d.get('label_dy', 70), p, 1.0, 0, wt='ExtraBold', size=d.get('size', 54))
def L_label(img, cam, mp, d, t, ctx):
    p = e_back(seg(t, d['t0'], d['t0'] + .3)) * (1 - sm(d.get('t1', 1e9) - .3, d.get('t1', 1e9), t))
    if p > 0: x, y = cam.proj(*mp.px(d['lonlat'])); put_text(img, d['text'], x, y + d.get('dy', 0), clamp(p), min(1, p), 0, wt=d.get('weight', 'ExtraBold'), size=d.get('size', 60), fill=tuple(d.get('color', [255, 255, 255])))
def L_measure(img, cam, mp, d, t, ctx):
    pr = e_out(seg(t, d['t0'], d['t0'] + .5));
    if pr <= 0: return
    a = np.array(cam.proj(*mp.px(d['a']))); b = np.array(cam.proj(*mp.px(d['b']))); mid = (a + b) / 2; v = b - a; Ln = np.linalg.norm(v); u = v / max(Ln, 1e-6); n = np.array([-u[1], u[0]]); a2 = mid - u * Ln / 2 * pr; b2 = mid + u * Ln / 2 * pr
    lay = np.zeros((H, W, 3), np.float32); cv2.line(lay, tuple(np.int32(a2)), tuple(np.int32(b2)), (255, 255, 255), 5, cv2.LINE_AA)
    for q, sg in ((a2, 1), (b2, -1)): cv2.line(lay, tuple(np.int32(q - n * 22)), tuple(np.int32(q + n * 22)), (255, 255, 255), 5, cv2.LINE_AA); cv2.fillPoly(lay, [np.array([q, q + u * sg * 22 + n * 11, q + u * sg * 22 - n * 11], np.int32)], (255, 255, 255), cv2.LINE_AA)
    add_layer(img, lay, .9, 1.0, 6); off = n * 90 * (1 if n[1] < 0 else -1); put_text(img, d['text'], mid[0] + off[0], mid[1] + off[1], pr, 1.0, 0, wt='ExtraBold', size=d.get('size', 66))
def L_traffic(img, cam, mp, d, t, ctx):
    P = mp.pxs(d['path']); dd = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; Lt = dd[-1]; n = d.get('n', 8); fade = sm(d['t0'], d['t0'] + .6, t) * (1 - sm(d.get('t1', 1e9) - .6, d.get('t1', 1e9), t)); spr = ctx['ship']
    if fade <= 0: return
    for i in range(n):
        for dirn in (1, -1):
            u = (i / n + t * d.get('speed', .04) * dirn * (.9 + .2 * ((i * 7) % 5) / 5)) % 1.0; s_ = u * Lt; k = min(max(int(np.searchsorted(dd, s_)), 1), len(P) - 1); f = (s_ - dd[k - 1]) / max(1e-6, dd[k] - dd[k - 1]); p = P[k - 1] + (P[k] - P[k - 1]) * f; tg = (P[k] - P[k - 1]) / max(1e-6, np.linalg.norm(P[k] - P[k - 1])); p = p + np.array([-tg[1], tg[0]]) * d.get('lane_px', 6) * dirn
            a = cam.proj(*p); length = d.get('len_px', 44); b = cam.proj(*(p + tg * length * dirn)); vx, vy = b[0] - a[0], b[1] - a[1]; pl = math.hypot(vx, vy)
            if not (-80 < a[0] < W + 80 and -80 < a[1] < H + 80) or pl < 4: continue
            sc = pl / spr.shape[0]; tail = cam.proj(*(p - tg * length * dirn * 1.5)); lay = line_layer(np.array([tail, a], np.float32), (220, 238, 245), max(2, int(pl * .12))); img += cv2.GaussianBlur(lay, (0, 0), 2.5) * .35 * fade
            shadow(img, a[0] + pl * .08, a[1] + pl * .1, pl * .1, pl * .4, .35 * fade, max(3, pl * .08)); blit(img, spr, a[0], a[1], sc, sc, math.atan2(vy, vx) + math.pi / 2, fade)

# ------------------------------------------------------------------ screen-space layers
def panel(img, x, y, w, h, a=.82, color=(10, 52, 104)):
    x0, y0, x1, y1 = int(x), int(y), int(min(W, x + w)), int(min(H, y + h))
    if x1 <= x0 or y1 <= y0: return
    reg = img[y0:y1, x0:x1]; blur = cv2.GaussianBlur(reg, (0, 0), 10); m = np.zeros(reg.shape[:2], np.float32); rr = 26
    cv2.rectangle(m, (rr, 0), (m.shape[1] - rr, m.shape[0]), 1, -1); cv2.rectangle(m, (0, rr), (m.shape[1], m.shape[0] - rr), 1, -1)
    for cx_, cy_ in ((rr, rr), (m.shape[1] - rr, rr), (rr, m.shape[0] - rr), (m.shape[1] - rr, m.shape[0] - rr)): cv2.circle(m, (cx_, cy_), rr, 1, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 1.0)[..., None]; img[y0:y1, x0:x1] = reg * (1 - m) + (blur * .55 + np.array(color, np.float32) * .45) * m * a + reg * m * (1 - a) * 0
    cv2.rectangle(img, (x0 + 1, y0 + 1), (x1 - 1, y1 - 1), (120, 170, 230), 1, cv2.LINE_AA)
def S_bars(img, d, t, ctx):
    rows = d['rows']; t0, t1 = d['t0'], d.get('t1', 1e9); k = d.get('scale', 1.0); pin = e_out(seg(t, t0, t0 + .55)); pout = e_in(seg(t, t1, t1 + .45)); side = d.get('side', 'right'); pw = int(W * (.40 if W > H else .90)); rh = 66 * k; ph = int(rh * len(rows) + 140 * k)
    px = lerp(W + 40, W - pw - (60 if W > H else (W - pw) / 2), pin) + pout * (pw + 120) if side == 'right' else lerp(-pw - 40, 60, pin) - pout * (pw + 120); py = d.get('y', int(H * (.18 if W > H else .1)))
    if pin <= 0 or px > W or px < -pw: return
    panel(img, px, py, pw, ph); ts = int(32 * k); put_text(img, d.get('title', ''), px + 30 * k + text_spr(d.get('title', ''), 'SemiBold', ts).shape[1] / 2 - 30, py + 48 * k, 1, 1, 0, wt='SemiBold', size=ts, fill=(190, 215, 255), shad=False)
    mx = max(r[1] for r in rows) * 1.1
    for i, r in enumerate(rows):
        nm, v = r[0], r[1]; hi = len(r) > 2 and r[2]; pr = e_out(seg(t, t0 + .25 + .12 * i, t0 + 1.25 + .12 * i)); val = v * pr
        for ch in d.get('changes', []):
            if ch['row'] == i: val = lerp(val, ch['to'], e_io(seg(t, ch['t0'], ch['t1'])))
        y_ = py + 120 * k + i * rh; col = tuple(r[3]) if len(r) > 3 else ((255, 220, 40) if hi else (235, 240, 250)); fs = int(30 * k)
        put_text(img, nm, px + 30 * k + text_spr(nm, 'SemiBold', fs).shape[1] / 2 - 30, y_ - 4 * k, pr, 1, 0, wt='SemiBold', size=fs, fill=col, shad=False)
        bx0 = int(px + pw * .40); bwid = int(pw * .40); cv2.rectangle(img, (bx0, int(y_ - 16 * k)), (bx0 + bwid, int(y_ + 8 * k)), (20, 60, 110), -1); bw = int(bwid * val / mx)
        if bw > 1: cv2.rectangle(img, (bx0, int(y_ - 16 * k)), (bx0 + bw, int(y_ + 8 * k)), col, -1, cv2.LINE_AA)
        put_text(img, f"{val:0.0f}{d.get('unit', '%')}", px + pw - 70 * k, y_ - 4 * k, pr, 1, 0, wt='ExtraBold' if hi else 'SemiBold', size=int(34 * k), fill=col, shad=False)
def S_text(img, d, t, ctx):
    p = e_back(seg(t, d['t0'], d['t0'] + .35)) * (1 - sm(d.get('t1', 1e9) - .35, d.get('t1', 1e9), t))
    if p > 0: put_text(img, d['text'], d['pos'][0] * W, d['pos'][1] * H + (1 - clamp(p)) * 14, clamp(p), min(1.05, p), d.get('rot', 0), wt=d.get('weight', 'ExtraBold'), size=d.get('size', 100), fill=tuple(d.get('color', [255, 255, 255])), stroke=d.get('stroke', 0), sfill=tuple(d.get('stroke_color', [0, 0, 0])))
def S_counter(img, d, t, ctx):
    p = e_out(seg(t, d['t0'], d['t0'] + d.get('dur', 1.0))); a = sm(d['t0'] - .0, d['t0'] + .25, t) * (1 - sm(d.get('t1', 1e9) - .3, d.get('t1', 1e9), t))
    if a <= 0: return
    val = d.get('from', 0) + (d['to'] - d.get('from', 0)) * p; txt = f"{d.get('prefix', '')}{val:,.{d.get('decimals', 0)}f}{d.get('suffix', '')}"; x, y = d['pos'][0] * W, d['pos'][1] * H; col = tuple(d.get('color', [120, 255, 130]))
    put_text(img, txt, x, y, a, 1.0, 0, wt='ExtraBold', size=d.get('size', 150), fill=col); lay = np.zeros((H, W, 3), np.float32); put_text(lay, txt, x, y, 1.0, 1.0, 0, wt='ExtraBold', size=d.get('size', 150), fill=col, shad=False); img += cv2.GaussianBlur(lay, (0, 0), 22) * .9 * a
def _stamp_spr(txt, color, size):
    k = ('stamp', txt, tuple(color), size)
    if k in C._TXT: return C._TXT[k]
    f = font('ExtraBold', size); bb = f.getbbox(txt); pad = 44; w, h = bb[2] - bb[0] + pad * 2 + 30, bb[3] - bb[1] + pad * 2 + 20
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); dr.rounded_rectangle((10, 10, w - 10, h - 10), 18, outline=tuple(color) + (255,), width=12); dr.text((w // 2 - (bb[2] + bb[0]) // 2, h // 2 - (bb[3] + bb[1]) // 2), txt, font=f, fill=tuple(color) + (255,))
    a = np.array(im).astype(np.float32); n = cv2.GaussianBlur(np.random.default_rng(3).random((h, w)).astype(np.float32), (0, 0), 1.2); a[..., 3] *= np.where(n > .44, 1.0, .35); a[..., 3] /= 255.; a[..., :3] *= a[..., 3:4]; C._TXT[k] = a; return a
def S_stamp(img, d, t, ctx):
    t0 = d['t0']; p = seg(t, t0, t0 + .16)
    if p <= 0: return
    s_ = lerp(2.4, 1.0, e_out(p)) + .06 * math.sin(clamp(seg(t, t0 + .16, t0 + .5)) * math.pi * 3) * (1 - seg(t, t0 + .16, t0 + .5)); a = clamp(p * 3) * (1 - sm(d.get('t1', 1e9), d.get('t1', 1e9) + .4, t)); x, y = d['pos'][0] * W, d['pos'][1] * H
    blit(img, _stamp_spr(d['text'], d.get('color', [205, 30, 30]), d.get('size', 150)), x, y, s_, s_, d.get('rot', -.12), a)
    if t0 < t < t0 + .35: lay = np.zeros((H, W, 3), np.float32); cv2.circle(lay, (int(x), int(y + 40)), int(60 + 380 * seg(t, t0 + .12, t0 + .35)), (255, 255, 255), 5, cv2.LINE_AA); img += lay * (1 - seg(t, t0 + .12, t0 + .35)) * .5
def person(img, x, y, h, color=(255, 255, 255), a=1.0, arms_up=0.0):
    if a <= 0: return
    c = tuple(int(v * a) for v in color); r = int(h * .13); cv2.circle(img, (int(x), int(y - h + r)), r, c, -1, cv2.LINE_AA); cv2.rectangle(img, (int(x - h * .17), int(y - h * .78)), (int(x + h * .17), int(y - h * .36)), c, -1, cv2.LINE_AA)
    for sx in (-1, 1): cv2.line(img, (int(x + sx * h * .09), int(y - h * .36)), (int(x + sx * h * .09), int(y)), c, max(2, int(h * .12)), cv2.LINE_AA)
    ay = y - h * .72; ex = h * .3; ey = lerp(h * .30, -h * .22, arms_up)
    for sx in (-1, 1): cv2.line(img, (int(x + sx * h * .17), int(ay)), (int(x + sx * ex), int(ay + ey)), c, max(2, int(h * .09)), cv2.LINE_AA)
def S_pictos(img, d, t, ctx):
    n = d['count']; cols = d.get('cols', min(n, 8)); h = d.get('h', 110 if W > H else 90); x0, y0 = d['pos'][0] * W, d['pos'][1] * H
    for i in range(n):
        p = e_back(seg(t, d['t0'] + .06 * i, d['t0'] + .06 * i + .35)); out = 1 - sm(d.get('t1', 1e9), d.get('t1', 1e9) + .4, t)
        if p > 0: r, c = divmod(i, cols); person(img, x0 + (c - cols / 2) * h * .62, y0 + r * h * 1.05 + (1 - clamp(p)) * 60, h, tuple(d.get('color', [255, 255, 255])), clamp(p) * out, d.get('arms_up', 0) * (.5 + .5 * math.sin(t * 8 + i)))
    if d.get('label'): put_text(img, d['label'], x0, y0 - h * 1.5, e_out(seg(t, d['t0'], d['t0'] + .4)), 1.0, 0, wt='ExtraBold', size=d.get('size', 80), fill=(255, 226, 60))
def S_sticker(img, d, t, ctx):
    p = e_back(seg(t, d['t0'], d['t0'] + .4)) * (1 - sm(d.get('t1', 1e9) - .3, d.get('t1', 1e9), t))
    if p > 0: spr = load_sprite(os.path.join(ctx['ws'].root, d['file']), d.get('scale', 1.0), crop=False); blit(img, spr, d['pos'][0] * W, d['pos'][1] * H, clamp(p) * d.get('size', 1), clamp(p) * d.get('size', 1), d.get('rot', 0), clamp(p))
def S_char(img, d, t, ctx):  # character as a sticker on a map / card
    p = e_back(seg(t, d['t0'], d['t0'] + .45)) * (1 - sm(d.get('t1', 1e9) - .35, d.get('t1', 1e9), t))
    if p <= 0: return
    st = d.get('state', 'idle')
    for ch in d.get('states', []):
        if t >= ch['t']: st = ch['state']
    spr = load_sprite(os.path.join(ctx['ws'].chars, d['char'], st + '.png'), .5); h = d.get('h', .3 * H); f = h / spr.shape[0]; x, y = d['pos'][0] * W, d['pos'][1] * H
    shadow(img, x, y - 4, h * .26, h * .035, .4 * clamp(p), h * .02); br = math.sin(t * 5.2) * .012; blit(img, spr, x, y, f * clamp(p) * (1 - br * .6), f * clamp(p) * (1 + br), d.get('rot', 0), clamp(p), .5, .935)

def L_flag(img, cam, mp, d, t, ctx):
    p = EASE['out'](seg(t, d['t0'], d['t0'] + d.get('dur', 1.2))); a = e_back(seg(t, d['t0'] - .0, d['t0'] + .3)) * (1 - sm(d.get('t1', 1e9) - .3, d.get('t1', 1e9), t))
    if a <= 0: return
    x, y = cam.proj(*mp.px(d['lonlat'])); h = d.get('h', 150) * (W / 1080); w = h * .62; ch = h * .26; ytop = y - h * clamp(a); cy_ = y - lerp(h * .08, h * .86, p) * clamp(a)
    cv2.line(img, (int(x), int(y)), (int(x), int(ytop)), (225, 225, 225), max(3, int(h * .035)), cv2.LINE_AA); cv2.circle(img, (int(x), int(ytop)), max(3, int(h * .04)), (230, 190, 60), -1, cv2.LINE_AA); cv2.circle(img, (int(x), int(y)), max(4, int(h * .05)), (40, 40, 40), -1, cv2.LINE_AA)
    st = d.get('stripes', [[116, 172, 223], [255, 255, 255], [116, 172, 223]]); n = len(st)
    for k, col in enumerate(st):
        top = []; bot = []
        for xx_ in np.linspace(0, w, 14):
            wave = 5 * math.sin(xx_ * .09 - t * 7) * (xx_ / w) * (h / 150); top.append((x + xx_, cy_ - ch / 2 + ch * k / n + wave)); bot.append((x + xx_, cy_ - ch / 2 + ch * (k + 1) / n + wave))
        cv2.fillPoly(img, [np.round(np.array(top + bot[::-1])).astype(np.int32)], tuple(col), cv2.LINE_AA)
    if d.get('sun', True): sw = 5 * math.sin(w * .5 * .09 - t * 7) * .5 * (h / 150); cv2.circle(img, (int(x + w / 2), int(cy_ + sw)), max(3, int(ch * .13)), (245, 190, 40), -1, cv2.LINE_AA)
def L_mchar(img, cam, mp, d, t, ctx):
    p = e_back(seg(t, d['t0'], d['t0'] + .45)) * (1 - sm(d.get('t1', 1e9) - .35, d.get('t1', 1e9), t))
    if p <= 0: return
    st = d.get('state', 'idle')
    for ch in d.get('states', []):
        if t >= ch['t']: st = ch['state']
    spr = load_sprite(os.path.join(ctx['ws'].chars, d['char'], st + '.png'), .5); h = d.get('h', .16 * H); f = h / spr.shape[0]; x, y = cam.proj(*mp.px(d['lonlat'])); x += d.get('dx', 0) * W; y += d.get('dy', 0) * H
    if d.get('say') and t >= d['t0'] + .3: put_text(img, d['say'], x, y - h * 1.18, e_back(seg(t, d['t0'] + .3, d['t0'] + .55)) * (1 - sm(d.get('t1', 1e9) - .4, d.get('t1', 1e9), t)), 1.0, d.get('rot', -.05), wt='ExtraBold', size=d.get('say_size', 70), fill=(255, 255, 255), stroke=7, sfill=(20, 20, 30))
    shadow(img, x, y - 3, h * .26, h * .035, .45 * clamp(p), h * .02); br = math.sin(t * 5 + hash(d['char']) % 7) * .012; blit(img, spr, x, y, f * clamp(p) * (1 - br * .6), f * clamp(p) * (1 + br), d.get('rot', 0), clamp(p), .5, .935)


# ---------------------------------------------------------------- premium text layers (override older big-text layers)
def _fs(d, default): return d.get('size', default)
def L_marker(img, cam, mp, d, t, ctx):
    p = e_back(seg(t, d['t0'], d['t0'] + .35)) * (1 - sm(d.get('t1', 1e9) - .3, d.get('t1', 1e9), t))
    if p <= 0: return
    x, y = cam.proj(*mp.px(d['lonlat'])); col = tuple(d.get('color', [240, 236, 228])); pul = .5 + .5 * math.sin((t - d['t0']) * 5)
    soft_ = MX.soft; soft_(img, x, y, 22 * (W / 1080), col, .55 * clamp(p), True); cv2.circle(img, (int(x), int(y)), max(3, int(6 * (W / 1080) * clamp(p))), (255, 255, 255), -1, cv2.LINE_AA)
    ph = ((t - d['t0']) * .9) % 1; lay = np.zeros((H, W, 3), np.float32); cv2.circle(lay, (int(x), int(y)), int((10 + 40 * ph) * (W / 1080)), [c * (1 - ph) * .8 for c in col], 2, cv2.LINE_AA); add_layer(img, lay, .6, 1.0, 5)
    if d.get('label'):
        dy = d.get('label_dy', -70) * (W / 1080); cv2.line(img, (int(x), int(y - 8)), (int(x), int(y + dy + 18)), (240, 236, 228), 1, cv2.LINE_AA); put_chip(img, d['label'], x, y + dy, clamp(p), min(1, p), 0, size=d.get('size', 34), wt='ui', color=tuple(d.get('text_color', C.IVORY)))
def L_label(img, cam, mp, d, t, ctx):
    p = e_back(seg(t, d['t0'], d['t0'] + .3)) * (1 - sm(d.get('t1', 1e9) - .3, d.get('t1', 1e9), t))
    if p > 0: x, y = cam.proj(*mp.px(d['lonlat'])); put_chip(img, d['text'], x, y + d.get('dy', 0) * K, clamp(p), min(1, p), 0, size=d.get('size', 36), wt='ui', color=tuple(d.get('color', C.IVORY)))
def L_measure(img, cam, mp, d, t, ctx):
    pr = e_out(seg(t, d['t0'], d['t0'] + .6)) * (1 - sm(d.get('t1', 1e9) - .3, d.get('t1', 1e9), t))
    if pr <= 0: return
    a = np.array(cam.proj(*mp.px(d['a']))); b = np.array(cam.proj(*mp.px(d['b']))); mid = (a + b) / 2; v = b - a; Ln = np.linalg.norm(v); u = v / max(Ln, 1e-6); n = np.array([-u[1], u[0]]); a2 = mid - u * Ln / 2 * pr; b2 = mid + u * Ln / 2 * pr
    lay = np.zeros((H, W, 3), np.float32); L_ = line_layer(np.array([a2, b2], np.float32), (246, 241, 232), max(2, int(3 * W / 1080)), dashed=int(16 * W / 1080)); lay += L_
    for q in (a2, b2): cv2.circle(lay, (int(q[0]), int(q[1])), int(7 * W / 1080), (255, 255, 255), -1, cv2.LINE_AA)
    add_layer(img, lay, .6, 1.0, 5); off = n * 70 * (W / 1080) * (1 if n[1] < 0 else -1); put_chip(img, d['text'], mid[0] + off[0], mid[1] + off[1], pr, 1.0, 0, size=d.get('size', 40), wt='serif_bold', color=C.IVORY)
def S_text(img, d, t, ctx):
    p = e_back(seg(t, d['t0'], d['t0'] + .35)) * (1 - sm(d.get('t1', 1e9) - .35, d.get('t1', 1e9), t))
    if p > 0: put_chip(img, d['text'], d['pos'][0] * W, d['pos'][1] * H + (1 - clamp(p)) * 12, clamp(p), min(1.03, p), d.get('rot', 0), size=d.get('size', 40), wt=d.get('weight', 'ui'), color=tuple(d.get('color', C.IVORY)), sub=d.get('sub'))
def S_date(img, d, t, ctx):
    p = e_out(seg(t, d['t0'], d['t0'] + .4)) * (1 - sm(d.get('t1', 1e9) - .35, d.get('t1', 1e9), t))
    if p > 0: put_chip(img, d['text'], W / 2, H * d.get('y', .075) + (1 - p) * -16, p, 1.0, 0, size=d.get('size', 42), wt='ui', color=C.IVORY)
def S_stat(img, d, t, ctx):
    p = e_out(seg(t, d['t0'], d['t0'] + d.get('dur', 1.2))); a = sm(d['t0'] - .0, d['t0'] + .3, t) * (1 - sm(d.get('t1', 1e9) - .35, d.get('t1', 1e9), t))
    if a <= 0: return
    val = d.get('from', 0) + (d['to'] - d.get('from', 0)) * p; txt = f"{d.get('prefix', '')}{val:,.{d.get('decimals', 0)}f}{d.get('suffix', '')}"
    put_chip(img, txt, d['pos'][0] * W, d['pos'][1] * H + (1 - a) * 14, a, 1.0, 0, size=d.get('size', 78), wt=d.get('weight', 'serif_bold'), color=tuple(d.get('color', C.IVORY)), sub=d.get('label'))
def S_dots(img, d, t, ctx):
    n = d['n']; x0, y0, x1, y1 = d['box'][0] * W, d['box'][1] * H, d['box'][2] * W, d['box'][3] * H; w, h = x1 - x0, y1 - y0
    cols = max(1, int(math.ceil(math.sqrt(n * w / h)))); rows = int(math.ceil(n / cols)); cell = min(w / cols, h / rows); r = max(2.0, cell * .36); fill = EASE['io'](seg(t, d['t0'], d['t1'])) * n; col = np.array(d.get('color', [220, 230, 240]), np.float32)
    a = sm(d['t0'] - .2, d['t0'] + .2, t) * (1 - sm(d.get('t_out', 1e9) - .4, d.get('t_out', 1e9), t))
    if a <= 0: return
    ox = x0 + (w - cols * cell) / 2; oy = y0 + (h - rows * cell) / 2
    for i in range(n):
        cx_ = ox + (i % cols + .5) * cell; cy_ = oy + (i // cols + .5) * cell
        if i + 1 <= fill: hot = max(0.0, 1 - (fill - i) / 6.0); cv2.circle(img, (int(cx_), int(cy_)), int(r * (1 + .5 * hot)), tuple(float(c) * (.82 + .18 * (1 - hot)) + 255 * hot * .3 for c in col), -1, cv2.LINE_AA)
        else: cv2.circle(img, (int(cx_), int(cy_)), int(r * .55), (255, 255, 255), -1, cv2.LINE_AA) if False else cv2.circle(img, (int(cx_), int(cy_)), max(1, int(r * .45)), (120, 135, 155), -1, cv2.LINE_AA)
    cnt = int(min(n, math.floor(fill + .0001))); put_chip(img, f"{cnt:,}", x0 + w / 2, y0 - 84 * (W / 1080), a, 1.0, 0, size=d.get('size', 62), wt='serif_bold', color=tuple(d.get('text_color', C.IVORY)), sub=d.get('label'))
def S_bubble(img, d, t, ctx):
    p = e_back(seg(t, d['t0'], d['t0'] + .4)) * (1 - sm(d.get('t1', 1e9) - .3, d.get('t1', 1e9), t))
    if p <= .02: return
    x, y = d['pos'][0] * W, d['pos'][1] * H; R = d.get('r', .1) * W * clamp(p); lay = np.zeros((H, W, 4), np.float32)
    shadow(img, x + 4, y + R * .95, R * 1.05, R * .22, .35 * clamp(p), R * .15)
    for k, (dx, dy, rr) in enumerate(((d.get('tail', [0, 1])[0] * R * 1.15, R * 1.35, R * .13), (d.get('tail', [0, 1])[0] * R * .95, R * 1.1, R * .2))):
        cv2.circle(img, (int(x + dx), int(y + dy)), int(max(2, rr)), (250, 250, 252), -1, cv2.LINE_AA)
    cv2.ellipse(img, (int(x), int(y)), (int(R * 1.15), int(R * .95)), 0, 0, 360, (250, 250, 252), -1, cv2.LINE_AA); cv2.ellipse(img, (int(x), int(y)), (int(R * 1.15), int(R * .95)), 0, 0, 360, (190, 200, 214), max(2, int(R * .04)), cv2.LINE_AA)
    ic = d['icon']; sc = R / 100.0
    if ic == 'island':
        spr = load_sprite(os.path.join(ctx['ws'].root, 'assets/island_icon.png'), 1.0, crop=False); f = (R * 1.6) / spr.shape[1]; blit(img, spr, x, y, f, f, 0, clamp(p))
    elif ic == 'chartdown':
        cv2.line(img, (int(x - 70 * sc), int(y + 55 * sc)), (int(x + 75 * sc), int(y + 55 * sc)), (120, 130, 150), max(2, int(5 * sc)), cv2.LINE_AA); cv2.line(img, (int(x - 70 * sc), int(y + 55 * sc)), (int(x - 70 * sc), int(y - 60 * sc)), (120, 130, 150), max(2, int(5 * sc)), cv2.LINE_AA)
        pts = np.array([[x - 62 * sc, y - 40 * sc], [x - 28 * sc, y - 12 * sc], [x - 8 * sc, y - 28 * sc], [x + 30 * sc, y + 22 * sc], [x + 62 * sc, y + 44 * sc]], np.float32); cv2.polylines(img, [np.round(pts).astype(np.int32)], False, (206, 92, 96), max(3, int(8 * sc)), cv2.LINE_AA)
        cv2.fillPoly(img, [np.array([[x + 72 * sc, y + 52 * sc], [x + 44 * sc, y + 46 * sc], [x + 62 * sc, y + 24 * sc]], np.int32)], (206, 92, 96), cv2.LINE_AA)
    elif ic == 'coin':
        cv2.circle(img, (int(x), int(y)), int(52 * sc), (214, 178, 96), -1, cv2.LINE_AA); cv2.circle(img, (int(x), int(y)), int(40 * sc), (236, 208, 140), max(2, int(5 * sc)), cv2.LINE_AA); cv2.line(img, (int(x - 6 * sc), int(y - 50 * sc)), (int(x + 12 * sc), int(y + 6 * sc)), (80, 70, 60), max(2, int(5 * sc)), cv2.LINE_AA); cv2.line(img, (int(x + 12 * sc), int(y + 6 * sc)), (int(x - 4 * sc), int(y + 50 * sc)), (80, 70, 60), max(2, int(5 * sc)), cv2.LINE_AA)
    elif ic == 'flag_ar': MX.draw_flag(img, x - 14 * sc, y + 62 * sc, 130 * sc, 'ar', 1.0, t)
    elif ic == 'flag_uk': MX.draw_flag(img, x - 14 * sc, y + 62 * sc, 130 * sc, 'uk', 1.0, t)
    elif ic == 'spark': star(img, x, y, 60 * sc, clamp(p), t * 2, (255, 240, 200))
    elif ic == 'binoc':
        for sx_ in (-30, 30):
            cv2.rectangle(img, (int(x + (sx_ - 20) * sc), int(y - 30 * sc)), (int(x + (sx_ + 20) * sc), int(y + 34 * sc)), (58, 66, 78), -1, cv2.LINE_AA); cv2.circle(img, (int(x + sx_ * sc), int(y + 34 * sc)), int(24 * sc), (46, 54, 66), -1, cv2.LINE_AA); cv2.circle(img, (int(x + sx_ * sc), int(y + 34 * sc)), int(15 * sc), (126, 188, 230), -1, cv2.LINE_AA); cv2.circle(img, (int(x + (sx_ - 5) * sc), int(y + 28 * sc)), int(4 * sc), (235, 246, 255), -1, cv2.LINE_AA)
        cv2.rectangle(img, (int(x - 14 * sc), int(y - 8 * sc)), (int(x + 14 * sc), int(y + 12 * sc)), (82, 92, 108), -1, cv2.LINE_AA)
    elif ic == 'qmark':
        th_ = max(3, int(13 * sc)); col_ = (92, 108, 138); cv2.ellipse(img, (int(x), int(y - 20 * sc)), (int(27 * sc), int(27 * sc)), 0, 160, 440, col_, th_, cv2.LINE_AA)
        cv2.line(img, (int(x + 3 * sc), int(y + 6 * sc)), (int(x), int(y + 22 * sc)), col_, th_, cv2.LINE_AA); cv2.circle(img, (int(x), int(y + 48 * sc)), int(8 * sc), col_, -1, cv2.LINE_AA)
    elif ic == 'cross':
        cv2.circle(img, (int(x), int(y)), int(56 * sc), (196, 84, 86), max(3, int(10 * sc)), cv2.LINE_AA); cv2.line(img, (int(x - 34 * sc), int(y - 34 * sc)), (int(x + 34 * sc), int(y + 34 * sc)), (196, 84, 86), max(3, int(10 * sc)), cv2.LINE_AA)
    elif ic == 'scroll':
        cv2.rectangle(img, (int(x - 44 * sc), int(y - 56 * sc)), (int(x + 44 * sc), int(y + 52 * sc)), (244, 236, 214), -1, cv2.LINE_AA); cv2.rectangle(img, (int(x - 44 * sc), int(y - 56 * sc)), (int(x + 44 * sc), int(y + 52 * sc)), (150, 128, 84), max(2, int(4 * sc)), cv2.LINE_AA)
        for k_ in range(4): cv2.line(img, (int(x - 28 * sc), int(y - 34 * sc + k_ * 18 * sc)), (int(x + 28 * sc), int(y - 34 * sc + k_ * 18 * sc)), (150, 128, 84), max(2, int(4 * sc)), cv2.LINE_AA)
        cv2.circle(img, (int(x + 24 * sc), int(y + 34 * sc)), int(13 * sc), (190, 70, 70), -1, cv2.LINE_AA)
    elif ic == 'fish':
        for dx_ in (-14, 18): 
            pts = np.array([[x + (dx_ - 38) * sc, y], [x + (dx_ - 10) * sc, y - 20 * sc], [x + (dx_ + 24) * sc, y], [x + (dx_ - 10) * sc, y + 20 * sc]], np.float32); cv2.fillPoly(img, [np.round(pts).astype(np.int32)], (120, 170, 210), cv2.LINE_AA)
            tail = np.array([[x + (dx_ + 20) * sc, y], [x + (dx_ + 44) * sc, y - 16 * sc], [x + (dx_ + 44) * sc, y + 16 * sc]], np.float32); cv2.fillPoly(img, [np.round(tail).astype(np.int32)], (120, 170, 210), cv2.LINE_AA); cv2.circle(img, (int(x + (dx_ - 26) * sc), int(y - 3 * sc)), max(2, int(3 * sc)), (30, 40, 56), -1, cv2.LINE_AA)
    elif ic == 'note':
        col_ = (96, 108, 146)
        for dx_ in (-24, 30): cv2.ellipse(img, (int(x + dx_ * sc), int(y + 34 * sc)), (int(17 * sc), int(12 * sc)), -20, 0, 360, col_, -1, cv2.LINE_AA); cv2.line(img, (int(x + (dx_ + 14) * sc), int(y + 30 * sc)), (int(x + (dx_ + 14) * sc), int(y - 44 * sc)), col_, max(3, int(7 * sc)), cv2.LINE_AA)
        cv2.line(img, (int(x - 10 * sc), int(y - 44 * sc)), (int(x + 44 * sc), int(y - 56 * sc)), col_, max(4, int(12 * sc)), cv2.LINE_AA)
    elif ic == 'flask':
        col_ = (96, 150, 196); pts_ = np.array([[x - 14 * sc, y - 56 * sc], [x + 14 * sc, y - 56 * sc], [x + 14 * sc, y - 14 * sc], [x + 48 * sc, y + 48 * sc], [x - 48 * sc, y + 48 * sc], [x - 14 * sc, y - 14 * sc]], np.float32)
        cv2.fillPoly(img, [np.round(pts_).astype(np.int32)], (214, 232, 244), cv2.LINE_AA); cv2.polylines(img, [np.round(pts_).astype(np.int32)], True, col_, max(3, int(6 * sc)), cv2.LINE_AA)
        cv2.fillPoly(img, [np.round(np.array([[x - 28 * sc, y + 10 * sc], [x + 28 * sc, y + 10 * sc], [x + 44 * sc, y + 44 * sc], [x - 44 * sc, y + 44 * sc]], np.float32)).astype(np.int32)], (120, 232, 170), cv2.LINE_AA)
        for k_ in range(3): cv2.circle(img, (int(x + (k_ - 1) * 20 * sc), int(y + 28 * sc - (k_ % 2) * 10 * sc)), max(2, int(4 * sc)), (230, 255, 240), -1, cv2.LINE_AA)
    elif ic == 'crown':
        col_ = (206, 164, 62); pts_ = np.array([[x - 50 * sc, y + 34 * sc], [x - 50 * sc, y - 26 * sc], [x - 24 * sc, y + 4 * sc], [x, y - 40 * sc], [x + 24 * sc, y + 4 * sc], [x + 50 * sc, y - 26 * sc], [x + 50 * sc, y + 34 * sc]], np.float32)
        cv2.fillPoly(img, [np.round(pts_).astype(np.int32)], col_, cv2.LINE_AA); cv2.polylines(img, [np.round(pts_).astype(np.int32)], True, (120, 84, 20), max(3, int(5 * sc)), cv2.LINE_AA)
        for dx_ in (-50, 0, 50): cv2.circle(img, (int(x + dx_ * sc), int(y + (-28 if dx_ else -42) * sc)), max(3, int(8 * sc)), (236, 220, 170), -1, cv2.LINE_AA)
    elif ic == 'book':
        cv2.rectangle(img, (int(x - 54 * sc), int(y - 40 * sc)), (int(x + 54 * sc), int(y + 42 * sc)), (92, 124, 176), -1, cv2.LINE_AA)
        cv2.rectangle(img, (int(x - 46 * sc), int(y - 34 * sc)), (int(x - 4 * sc), int(y + 36 * sc)), (246, 240, 224), -1, cv2.LINE_AA); cv2.rectangle(img, (int(x + 4 * sc), int(y - 34 * sc)), (int(x + 46 * sc), int(y + 36 * sc)), (246, 240, 224), -1, cv2.LINE_AA)
        for k_ in range(4): cv2.line(img, (int(x - 38 * sc), int(y - 20 * sc + k_ * 14 * sc)), (int(x - 12 * sc), int(y - 20 * sc + k_ * 14 * sc)), (150, 140, 120), max(2, int(3 * sc)), cv2.LINE_AA); cv2.line(img, (int(x + 12 * sc), int(y - 20 * sc + k_ * 14 * sc)), (int(x + 38 * sc), int(y - 20 * sc + k_ * 14 * sc)), (150, 140, 120), max(2, int(3 * sc)), cv2.LINE_AA)
    elif ic.startswith('asset:'):
        spr = load_sprite(os.path.join(ctx['ws'].assets, ic[6:] + '.png'), 1.0, crop=True); f = (R * 1.35) / max(spr.shape[:2]); blit(img, spr, x, y, f, f, 0, clamp(p))
    elif ic.startswith('flag:'): MX.draw_flag(img, x - 14 * sc, y + 62 * sc, 130 * sc, ic[5:], 1.0, t)

def S_mbubble(img, d, t, ctx):
    """speech/icon bubble anchored to a map point (follows the camera): lonlat + dx,dy (fractions of the frame)"""
    x, y = ctx['cam'].proj(*ctx['mp'].px(d['lonlat'])); dd = dict(d); dd['pos'] = [x / W + d.get('dx', 0), y / H + d.get('dy', -.12)]; S_bubble(img, dd, t, ctx)
SCREEN_EXTRA = {'date': S_date, 'stat': S_stat, 'dots': S_dots, 'bubble': S_bubble, 'mbubble': S_mbubble}


def _centroid_R(cam, rings):
    allpts = np.vstack(rings); cen = cam.proj(*allpts.mean(axis=0)); R = max(np.hypot(*(cam.projp(allpts) - np.array(cen)).T)) * 1.15 + 40 * K; return cen, R
def L_zonefill(img, cam, mp, d, t, ctx):
    """AREA highlight (mandatory for every country/region named): polygons (lon/lat rings) and/or plate regions; colour floods outward from the centre,
    a bright rim traces the border, soft pulse while active; land_only clips to the real coastline so a hand-drawn border never paints the sea.
    Works inside the polygon's screen bounding box only (fast, also at 2x supersampling)."""
    t0, t1 = d['t0'], d.get('t1', 1e9); a_in = e_out(seg(t, t0, t0 + d.get('fill_s', 1.3))); a = a_in * (1 - sm(t1 - d.get('out_s', .6), t1, t))
    if a <= .004: return
    rings = [mp.pxs(p) for p in d.get('polygons', [])]
    for nm in d.get('regions', []): rings += [r for poly in mp.region_rings(nm) for r in poly]
    if not rings: return
    sp = [cam.projp(r) for r in rings]; allp = np.vstack(sp); pad = int(60 * K)
    x0, y0 = int(max(0, np.floor(allp[:, 0].min()) - pad)), int(max(0, np.floor(allp[:, 1].min()) - pad)); x1, y1 = int(min(W, np.ceil(allp[:, 0].max()) + pad)), int(min(H, np.ceil(allp[:, 1].max()) + pad))
    if x1 - x0 < 8 or y1 - y0 < 8: return
    h_, w_ = y1 - y0, x1 - x0; off = np.array([x0, y0], np.float32); m = np.zeros((h_, w_), np.float32)
    for s_ in sp:
        if len(s_) >= 3: cv2.fillPoly(m, [np.round((s_ - off) * 16).astype(np.int32)], 1.0, cv2.LINE_AA, shift=4)
    if d.get('clip'):
        cm = np.zeros((h_, w_), np.float32)
        for p in d['clip']:
            q = cam.projp(mp.pxs(p)); cv2.fillPoly(cm, [np.round((q - off) * 16).astype(np.int32)], 1.0, cv2.LINE_AA, shift=4)
        m *= cm
    if d.get('land_only', True):
        if ctx.get('_lm_key') != (id(cam), mp.meta.name if hasattr(mp.meta, 'name') else 0, t): ctx['_lm'] = np.clip((mp.land_plate().render(cam, 'const', (0, 0, 0))[..., 0] / 255.0 - .35) * 4, 0, 1); ctx['_lm_key'] = (id(cam), mp.meta.name if hasattr(mp.meta, 'name') else 0, t)
        m *= ctx['_lm'][y0:y1, x0:x1]
    cen = allp.mean(axis=0) - off; R = float(np.hypot(*(allp - allp.mean(axis=0)).T).max()) * 1.15 + 40 * K
    yy_, xx_ = np.mgrid[0:h_, 0:w_].astype(np.float32); reveal = np.clip((a_in * R * 1.05 - np.hypot(xx_ - cen[0], yy_ - cen[1])) / (150 * K), 0, 1)
    mm = cv2.GaussianBlur(m, (0, 0), 1.2 * K) * reveal; col = np.array(d.get('color', [255, 196, 70]), np.float32); pul = .5 + .5 * math.sin((t - t0) * 3.2)
    fa = d.get('fill_a', .5) * (1 + .10 * pul) * a; roi = img[y0:y1, x0:x1]; roi[:] = roi * (1 - fa * mm[..., None]) + col * fa * mm[..., None]
    k = max(3, int(d.get('rim', 6) * K)); er = cv2.erode(m, np.ones((k, k), np.uint8)); rim = cv2.GaussianBlur(np.clip(m - er, 0, 1), (0, 0), 1.6 * K) * reveal
    roi += rim[..., None] * (col * .55 + 120) * (.95 * a * d.get('rim_gain', 1.0)); roi += cv2.GaussianBlur(rim, (0, 0), 7 * K)[..., None] * col * (.9 * a * d.get('rim_gain', 1.0))
    if d.get('sweep', True):   # a light running along the border
        ys, xs = np.nonzero(rim > .5)
        if len(xs) > 40:
            ang = np.arctan2(ys - cen[1], xs - cen[0]); ph = ((t - t0) * .45 % 1.0) * 6.2832 - 3.1416; dd = np.abs(((ang - ph + 3.1416) % 6.2832) - 3.1416); w_g = np.exp(-(dd / .22) ** 2) * a
            lay = np.zeros((h_, w_), np.float32); lay[ys, xs] = w_g; lay = cv2.GaussianBlur(lay, (0, 0), 3 * K); roi += lay[..., None] * np.array([255, 250, 235], np.float32) * 1.4
def S_timeline(img, d, t, ctx):
    """slim premium timeline at the bottom: line + year ticks + a glowing marker whose year follows the story (key: [[t, year], ...])"""
    key = d['key']; a = sm(d['t0'], d['t0'] + .6, t) * (1 - sm(d.get('t1', 1e9) - .5, d.get('t1', 1e9), t))
    if a <= .01: return
    y0, y1 = d['span']; x0, x1 = d.get('x', [.14, .86]); yy_ = d.get('y', .955) * H; X = lambda yr: (x0 + (x1 - x0) * (yr - y0) / (y1 - y0)) * W
    cur = key[0][1] if t <= key[0][0] else (key[-1][1] if t >= key[-1][0] else next(p[1] + (q[1] - p[1]) * e_io(seg(t, p[0], q[0])) for p, q in zip(key[:-1], key[1:]) if p[0] <= t <= q[0]))
    lay = np.zeros((H, W, 3), np.float32); cv2.line(lay, (int(X(y0)), int(yy_)), (int(X(y1)), int(yy_)), (150, 160, 175), max(1, int(2 * K)), cv2.LINE_AA)
    cv2.line(lay, (int(X(y0)), int(yy_)), (int(X(cur)), int(yy_)), (246, 236, 214), max(2, int(3 * K)), cv2.LINE_AA)
    for ev in d['events']:
        on = cur >= ev - .5; xx = int(X(ev)); cv2.line(lay, (xx, int(yy_ - 9 * K)), (xx, int(yy_ + 9 * K)), (246, 236, 214) if on else (130, 140, 155), max(1, int(2 * K)), cv2.LINE_AA)
    img += lay * (.85 * a)
    for ev in d['events']:
        on = cur >= ev - .5; put_text(img, str(ev), X(ev), yy_ + 30 * K, a * (1.0 if on else .55) * clamp((abs(cur - ev) - 4) / 8.0), 1.0, 0, wt='ui_light', size=int(24 * K), fill=(246, 236, 214), shad=False)
    for ev in d['events']:
        pass
    mx = X(cur); put_text(img, str(int(round(cur))), mx, yy_ - 50 * K, a, 1.0, 0, wt='ui_bold', size=int(30 * K), fill=(255, 246, 226), shad=False); soft_ = MX.soft; soft_(img, mx, yy_, 26 * K, (255, 226, 160), .55 * a, True); cv2.circle(img, (int(mx), int(yy_)), max(3, int(6 * K)), (255, 250, 235), -1, cv2.LINE_AA)

SCREEN_EXTRA['timeline'] = S_timeline
MAP_LAYERS = {'zonefill': L_zonefill, 'flag': L_flag, 'mchar': L_mchar, 'region': L_region, 'border': L_border, 'route': L_route, 'arrow': L_arrow, 'marker': L_marker, 'label': L_label, 'measure': L_measure, 'traffic': L_traffic}
SCREEN_LAYERS = {'bars': S_bars, 'text': S_text, 'counter': S_stat, 'stamp': S_text, 'pictos': S_pictos, 'sticker': S_sticker, 'char': S_char, **SCREEN_EXTRA}

# ------------------------------------------------------------------ map shot
def render_map(shot, t, ctx):
    ws = ctx['ws']; mp = MapPlate.get(ws, shot['plate']); acts = {a['id']: a for a in shot.get('actors', [])}; cam = cam_at(mp, shot['camera'], t, acts)
    for sk in shot.get('shakes', []):  # camera shake on impacts: {t, dur, amp(px)}
        if sk['t'] <= t <= sk['t'] + sk['dur']: u = 1 - (t - sk['t']) / sk['dur']; amp = sk.get('amp', 14) * u * u / max(cam.s, 1e-6); cam.cx += math.sin(t * 61) * amp; cam.cy += math.cos(t * 53) * amp * .8; cam.rot += math.sin(t * 47) * .004 * u
    img = mp.plate.render(cam, 'const', getattr(mp.meta, 'deep', None)) if getattr(mp.meta, 'deep', None) else mp.plate.render(cam); haze(img, cam.pitch)
    for sk_ in ([shot['sat']] if isinstance(shot.get('sat'), (int, float)) else []):
        g_ = img.mean(axis=2, keepdims=True); img[:] = g_ + (img - g_) * sk_
    if isinstance(shot.get('sat'), list):   # [[t, sat], ...] keyed saturation (map desaturates, highlights stay vivid)
        sk = shot['sat']; sv = sk[0][1] if t <= sk[0][0] else (sk[-1][1] if t >= sk[-1][0] else next(p[1] + (q[1] - p[1]) * e_io(seg(t, p[0], q[0])) for p, q in zip(sk[:-1], sk[1:]) if p[0] <= t <= q[0]))
        g_ = img.mean(axis=2, keepdims=True); img[:] = g_ + (img - g_) * sv
    if shot.get('ocean_life', True): MX.ocean_life(img, cam, mp, t, shot.get('shimmer', .6))
    if shot.get('cloud_shadows', False): MX.cloud_shadows(img, cam, mp, t, shot.get('cloud_shadow_amt', .22))
    for cs in shot.get('clouds', []): CL.apply(img, cam, cs, t, cam_at(mp, shot['camera'], cs['t0'], acts))
    for sp in shot.get('spotlight', []):
        a_ = sm(sp['t0'], sp.get('t0', 0) + sp.get('ramp', 1.0), t) * ((1 - sm(sp.get('t1', 1e9) - .6, sp.get('t1', 1e9), t)) if 't1' in sp else 1)
        if a_ <= 0: continue
        tg = sp['target']
        if 'region' in tg: rings = [r for poly in mp.region_rings(tg['region']) for r in poly]; m = np.clip(poly_mask(cam, rings, 70 * (W / 1920)) * 1.2, 0, 1)
        elif 'polyline' in tg: m = focus_mask(cam, mp.pxs(tg['polyline']), tg.get('width_km', 30) / mp.meta.km_per_px() * cam.s, 110)
        elif 'actor' in tg: p = MX.actor_px(acts[tg['actor']], t, mp, acts); m = focus_mask(cam, [p], tg.get('radius_km', 80) * 2 / mp.meta.km_per_px() * cam.s, 140)
        else: c = mp.px(tg['point']); m = focus_mask(cam, [c], tg.get('radius_km', 80) * 2 / mp.meta.km_per_px() * cam.s, 140)
        spotlight(img, m, lerp(1, sp.get('dim', .62), a_), lerp(1, sp.get('boost', 1.18), a_))
    for ly in shot.get('layers', []):
        if ly.get('type') in MAP_LAYERS and t >= ly['t0'] - .05 and t <= ly.get('t1', 1e9) + .6: MAP_LAYERS[ly['type']](img, cam, mp, ly, t, ctx)
    MX.draw_fx_below(img, cam, mp, shot, t, ctx)
    MX.draw_actors(img, cam, mp, shot, t, ctx)
    MX.draw_fx(img, cam, mp, shot, t, ctx)
    tilt_shift_ = shot.get('tilt_shift', 1.0)
    if tilt_shift_: MX.tilt_shift(img, cam, tilt_shift_)
    ctx['cam'] = cam; ctx['mp'] = mp
    return img

# ------------------------------------------------------------------ env shot
_WARNED = set()
class Env:
    cache = {}
    def __init__(self, ws, name):
        self.dir = os.path.join(ws.envs, name); self.spec = json.load(open(os.path.join(self.dir, 'spec.json'))); self.views = {}
    @classmethod
    def get(cls, ws, name):
        if name not in cls.cache: cls.cache[name] = Env(ws, name)
        return cls.cache[name]
    def view(self, name):
        if name in self.views: return self.views[name]
        v = [x for x in self.spec['views'] if x['name'] == name][0]; frames = []
        if 'path' in v:
            n = v['path']['frames']
            for i in range(n):
                fn = f'{name}_{i:04d}'; frames.append((Plate(os.path.join(self.dir, fn + '_bg.png')), Plate(os.path.join(self.dir, fn + '_fg.png'), rgba=True) if os.path.exists(os.path.join(self.dir, fn + '_fg.png')) else None))
        else: frames.append((Plate(os.path.join(self.dir, name + '_bg.png')), Plate(os.path.join(self.dir, name + '_fg.png'), rgba=True) if os.path.exists(os.path.join(self.dir, name + '_fg.png')) else None))
        self.views[name] = (v, frames); return self.views[name]
def cam3d(v, u):
    if 'path' in v: a, b = v['path']['from'], v['path']['to']; pos = [lerp(a['pos'][i], b['pos'][i], u) for i in range(3)]; look = [lerp(a['look'][i], b['look'][i], u) for i in range(3)]; fov = lerp(a.get('fov', v.get('fov', 40)), b.get('fov', v.get('fov', 40)), u)
    else: pos, look, fov = v['pos'], v['look'], v.get('fov', 40)
    return pos, look, fov
def project3d(v, u, p):
    pos, look, fov = cam3d(v, u); pos, look, p = np.array(pos, float), np.array(look, float), np.array(p, float); f = look - pos; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); up = np.cross(r, f); d = p - pos
    xc, yc, zc = d @ r, d @ up, d @ f; w, h = v.get('width', 1920), v.get('height', 1080); tn = math.tan(math.radians(fov) / 2); sx = W / w; sy = H / h; asp = w / h
    return ((xc / zc / (tn * asp) * .5 + .5) * w, (-yc / zc / tn * .5 + .5) * h, zc)
def char_state(c, t):
    st = c.get('state', 'idle'); pos = np.array(c['at'], float); mov = None
    if 'enter' in c: e = c['enter']; pos0 = np.array(e['from'], float); p = EASE['io'](seg(t, e['t0'], e['t1'])); pos = pos0 + (np.array(c['at'], float) - pos0) * p; mov = p < 1 and p > 0
    xs = [pos]; cur = pos.copy(); jump = 0.0; shake = 0.0; say = None
    for s in sorted(c.get('script', []), key=lambda s: s['t']):
        if 'state' in s and t >= s['t']: st = s['state']
        if 'move_to' in s:
            a = cur if t >= s['t'] else cur; b = np.array(s['move_to'], float); u = seg(t, s['t'], s['t'] + s.get('dur', 1.0))
            if t >= s['t']:
                if u < 1: pos = a + (b - a) * EASE['io'](u); mov = True
                else: pos = b; cur = b
        if 'jump' in s and s['t'] <= t <= s['t'] + s.get('dur', .5): uu = (t - s['t']) / s.get('dur', .5); jump = 4 * s['jump'] * uu * (1 - uu)
        if 'shake' in s and s['t'] <= t <= s['t'] + s['shake']: shake = (1 - (t - s['t']) / s['shake'])
        if 'say' in s and s['t'] <= t <= s['t'] + s.get('dur', 1.5): say = s
    if 'exit' in c and t >= c['exit']['t0']: e = c['exit']; pos = np.array(c.get('at'), float) + (np.array(e['to'], float) - np.array(c['at'], float)) * EASE['io'](seg(t, e['t0'], e['t1'])); mov = seg(t, e['t0'], e['t1']) < 1
    return st, pos, bool(mov), jump, shake, say
def render_env(shot, t, ctx):
    ws = ctx['ws']; env = Env.get(ws, shot['env']); v, frames = env.view(shot.get('view', 'main')); u = seg(t, shot['t0'], shot['t1']); idx = u * (len(frames) - 1); i0 = int(idx); i1 = min(len(frames) - 1, i0 + 1); fr = idx - i0
    ca = shot.get('camera', {}); k = lerp(ca.get('push', [1.0, 1.0])[0], ca.get('push', [1.0, 1.0])[1], EASE['io'](u)); pan = [lerp(ca.get('pan', [0, 0, 0, 0])[i], ca.get('pan', [0, 0, 0, 0])[i + 2], EASE['io'](u)) for i in range(2)]; yaw = lerp(*ca.get('yaw', [0, 0])[:2], u) if 'yaw' in ca else 0
    sx_ = W / v.get('width', 1920)
    base = Cam(v.get('width', 1920) / 2 + pan[0], v.get('height', 1080) / 2 + pan[1], k * sx_, 0, 0, yaw); img = frames[i0][0].render(base, 'rep')
    if fr > 0 and i1 != i0: img = img * (1 - fr) + frames[i1][0].render(base, 'rep') * fr
    chars = []
    for c in shot.get('characters', []):
        st, pos, moving, jump, shake, say = char_state(c, t)
        if 'enter' in c and t < c['enter']['t0']: continue
        if 'exit' in c and t > c['exit']['t1']: continue
        px, py, dz = project3d(v, u, [pos[0], 0, pos[1]]); px2, py2, _ = project3d(v, u, [pos[0], 1, pos[1]]); ppm = abs(py - py2)
        sxp, syp = base.proj(px, py); k_ = base.local_scale(px, py, 10)
        entering = 'enter' in c and t < c['enter']['t1'] + .05
        if not entering and not (-.02 * W < sxp < 1.02 * W) or syp > H * 1.01 or syp - c.get('height_m', 1.3) * ppm * k_ < -.05 * H:
            if (c['id'], int(t)) not in _WARNED: _WARNED.add((c['id'], int(t))); print(f"WARN t={t:.1f}s character '{c['id']}' is partly outside the frame (feet/head cut) - move it or change the camera view", file=sys.stderr)
        chars.append((dz, c, st, (sxp, syp), ppm * k_, moving, jump, shake, say, pos))
    fgz = env.spec.get('fg_z', -1e9)
    def draw_fg():
        if frames[i0][1] is not None:
            fgp = frames[i0][1]; kfg = Cam(base.cx, base.cy, base.s * 1.0, 0, 0, yaw * 1.5); o = fgp.render(kfg, 'const'); a = o[..., 3:4]; img[:] = img * (1 - a) + o[..., :3]
    def draw_char(dz, c, st, x, y, ppm, moving, jump, shake, say, pos):
        spr = load_sprite(os.path.join(ws.chars, c['id'], st + '.png'), .5); hm = c.get('height_m', 1.3); h = hm * ppm; f = h / spr.shape[0]; bob = (abs(math.sin(t * 9)) * .025 * h if moving else 0); tilt = (math.sin(t * 9) * .03 if moving else 0) + shake * .05 * math.sin(t * 40)
        enter_p = seg(t, c['enter']['t0'], c['enter']['t0'] + .35) if 'enter' in c else 1
        shadow(img, x, y - 3, h * .27 * (1 - .3 * jump / max(hm, .01)), h * .035, .42, h * .025); fl = -1 if c.get('flip') else 1; br = math.sin(t * 5 + hash(c['id']) % 7) * .01
        blit(img, spr, x + shake * h * .012 * math.sin(t * 55), y - bob - jump * ppm, f * fl * (1 - br * .6), f * (1 + br), tilt, enter_p, .5, .935)
        if say:
            sx0 = seg(t, say['t'], say['t'] + .2); tw_ = text_spr(say['say'], 'ExtraBold', say.get('size', 90 if W > H else 70), stroke=8).shape[1] * .5 + 30; sx_txt = min(W - tw_, max(tw_, x + say.get('dx', 0) * h))
            put_text(img, say['say'], sx_txt, y - h * 1.12, e_back(sx0) * (1 - sm(say['t'] + say.get('dur', 1.5) - .25, say['t'] + say.get('dur', 1.5), t)), 1.0, say.get('rot', -.04), wt='ExtraBold', size=say.get('size', 90 if W > H else 70), fill=tuple(say.get('color', [255, 255, 255])), stroke=8, sfill=(30, 20, 10))
    drawn_fg = False
    for dz, c, st, (x, y), ppm, moving, jump, shake, say, pos in sorted(chars, key=lambda a: -a[0]):
        if not drawn_fg and pos[1] >= fgz: draw_fg(); drawn_fg = True
        draw_char(dz, c, st, x, y, ppm, moving, jump, shake, say, pos)
    if not drawn_fg: draw_fg()
    return img

# ------------------------------------------------------------------ composition
def render_shot(shot, t, ctx):
    img = render_map(shot, t, ctx) if shot['type'] == 'map' else (render_env(shot, t, ctx) if shot['type'] == 'env' else np.zeros((H, W, 3), np.float32) + NAVY)
    for ly in shot.get('layers', []):
        if ly.get('type') in SCREEN_LAYERS and t >= ly['t0'] - .02 and t <= ly.get('t1', 1e9) + .6: SCREEN_LAYERS[ly['type']](img, ly, t, ctx)
    return img
def frame_at(spec, f, ctx):
    t = f / FPS; img = None; C.BOXES.clear()
    for shot in spec['shots']:
        if shot['t0'] <= t < shot['t1'] + shot.get('overlap', 0):
            im = render_shot(shot, t, ctx); fi = shot.get('fade_in', 0.0); a = sm(shot['t0'], shot['t0'] + fi, t) if fi > 0 else 1.0
            img = im if img is None or a >= 1 else img * (1 - a) + im * a
    if img is None: img = np.zeros((H, W, 3), np.float32) + NAVY
    for g in spec.get('grade', []):
        if g['t0'] - .6 <= t <= g.get('t1', 1e9): a = sm(g['t0'] - .2, g['t0'] + .9, t) * (1 - sm(g.get('t1', 1e9) - .5, g.get('t1', 1e9), t) if 't1' in g else 1); grade(img, g['type'], a * g.get('amt', 1))
    for tr in spec.get('transitions', []):
        tw = tr['t']; ty = tr.get('type', 'whip')
        if ty == 'whip' and tw - .12 <= t <= tw + .42: q = seg(t, tw - .12, tw + .1) if t < tw + .1 else 1 - seg(t, tw + .1, tw + .42); img = motion_blur(img, 420 * q * tr.get('dir', 1) * (W / 1920), 15); img = zoom_blur(img, .05 * q)
        elif ty == 'zoom' and tw - .3 <= t <= tw + .3: img = zoom_blur(img, .08 * math.sin(seg(t, tw - .3, tw + .3) * math.pi))
        elif ty == 'flash' and tw <= t <= tw + .3: img += 255 * (1 - seg(t, tw, tw + .3)) * .8
        elif ty == 'dip' and tw - .25 <= t <= tw + .25: img *= abs(t - tw) / .25
    if not any(sh['type'] == 'env' and sh['t0'] <= t < sh['t1'] for sh in spec['shots']):
        for ly in spec.get('overlays', []):
            if ly.get('type') in SCREEN_LAYERS and t >= ly['t0'] - .02 and t <= ly.get('t1', 1e9) + .6: SCREEN_LAYERS[ly['type']](img, ly, t, ctx)
    for pair in C.check_boxes(t):
        if (pair, int(t)) not in _WARNED: _WARNED.add((pair, int(t))); print(f'WARN t={t:.1f}s text overlap: {pair[0]!r} x {pair[1]!r}', file=sys.stderr)
    if spec.get('bloom'): C.bloom(img, spec['bloom'].get('thr', 168.0), spec['bloom'].get('amt', .3), spec['bloom'].get('sigma', 14.0))
    if spec.get('exposure') and not any(sh['type'] == 'env' and sh['t0'] <= t < sh['t1'] for sh in spec['shots']): img *= spec['exposure']
    return finish(img, f, t, spec['duration'], spec.get('fade_in', .25), spec.get('fade_out', .5))
