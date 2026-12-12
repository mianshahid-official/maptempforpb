"""core.py - format, easing, 3D camera (homography), plates, sprites, text, fx.  Format-agnostic: call set_format('16x9'|'9x16') first."""
import math, os, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FMT = {'16x9': (1920, 1080), '9x16': (1080, 1920)}
W, H = FMT['16x9']; FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIRS = [os.path.join(HERE, 'fonts'), '/usr/share/fonts/opentype/inter', '/usr/share/fonts/truetype/inter', '/usr/share/fonts/truetype/dejavu', '/Library/Fonts', os.path.expanduser('~/Library/Fonts'), 'C:/Windows/Fonts']
K = 1.0   # frame scale vs 1080-wide design space (>1 when supersampling)
def set_format(fmt, fps=30, ss=1.0):
    """ss = supersampling factor: render at ss x size, build.py downsamples (INTER_AREA) to the delivery size -> '4K feel' on a 1080p file."""
    global W, H, FPS, VIG, GR, yy, xx, K
    W, H = [int(round(v * ss / 2)) * 2 for v in FMT[fmt]]; FPS = fps; K = W / (1080.0 if W < H else 1920.0) if False else W / FMT[fmt][0] * (FMT[fmt][0] / 1080.0 if fmt == '9x16' else FMT[fmt][0] / 1920.0)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    VIG = (1 - .38 * np.clip(np.hypot((xx - W / 2) / (W * .62), (yy - H / 2) / (H * .62)) - .5, 0, 1) ** 1.3)[..., None]
    r = np.random.default_rng(1); GR = [(r.standard_normal((H, W)).astype(np.float32) * (1.1 * ss ** .5)) for _ in range(3)]
    return W, H
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x)); lerp = lambda a, b, t: a + (b - a) * t
def sm(a, b, x): t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t)
def e_io(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def e_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def e_in(x): x = clamp(x); return x ** 3
def e_back(x, c=1.9): x = clamp(x); return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else (1.0 if t >= a else 0.0)
EASE = {'io': e_io, 'out': e_out, 'in': e_in, 'lin': clamp}
NAVY = np.array([5, 15, 28], np.float32)

# ------------------------------------------------------------------ 3D camera (homography)
class Cam:
    """cx,cy = plate-pixel point at screen anchor; s = screen px per plate px; rot/pitch/yaw radians (pitch: far side up)."""
    def __init__(s, cx, cy, sc, rot=0.0, pitch=0.0, yaw=0.0, anchor=None): s.cx, s.cy, s.s, s.rot, s.pitch, s.yaw = cx, cy, sc, rot, pitch, yaw; s.anchor = anchor or (W / 2, H / 2)
    def M(s):
        c, sn = math.cos(s.rot), math.sin(s.rot)
        Aq = np.array([[c * s.s, -sn * s.s, -(c * s.cx - sn * s.cy) * s.s], [sn * s.s, c * s.s, -(sn * s.cx + c * s.cy) * s.s], [0, 0, 1]], np.float64)
        f = 1.7 * H; cp, sp, cy_, sy = math.cos(s.pitch), math.sin(s.pitch), math.cos(s.yaw), math.sin(s.yaw)
        Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]); Ry = np.array([[cy_, 0, sy], [0, 1, 0], [-sy, 0, cy_]]); R = Ry @ Rx
        Mp = np.array([[f * R[0, 0], f * R[0, 1], 0], [f * R[1, 0], f * R[1, 1], 0], [R[2, 0], R[2, 1], f]])
        return np.array([[1, 0, s.anchor[0]], [0, 1, s.anchor[1]], [0, 0, 1]], np.float64) @ Mp @ Aq
    def proj(s, x, y): v = s.M() @ np.array([x, y, 1.0]); return (float(v[0] / v[2]), float(v[1] / v[2]))
    def projp(s, pts):
        if len(pts) == 0: return np.zeros((0, 2), np.float32)
        P = np.c_[np.asarray(pts, np.float64), np.ones(len(pts))] @ s.M().T; return (P[:, :2] / P[:, 2:3]).astype(np.float32)
    def local_scale(s, x, y, d=20.0): a = s.proj(x, y); b = s.proj(x + d, y); return math.hypot(b[0] - a[0], b[1] - a[1]) / d
class Plate:
    def __init__(self, path, rgba=False, ref_width=None):
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED if rgba else cv2.IMREAD_COLOR)
        if im is None: raise FileNotFoundError(path)
        if rgba: im = im[:, :, [2, 1, 0, 3]].astype(np.float32); im[..., 3] /= 255.; im[..., :3] *= im[..., 3:4]
        else: im = im[:, :, ::-1]
        self.rgba = rgba; self.lv = [np.ascontiguousarray(im)]
        for i in range(5): self.lv.append(cv2.resize(self.lv[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
        self.w, self.h = im.shape[1], im.shape[0]; self.k0 = (self.w / ref_width) if ref_width else 1.0
    def render(self, cam, border='reflect', fill=None):
        k = cam.s / self.k0; lvl = int(clamp(math.floor(math.log2(1 / max(k, 1e-5)) + .35), 0, 5)); sc = 2 ** lvl / self.k0
        Hm = cam.M() @ np.diag([sc, sc, 1.0]); mode = {'reflect': cv2.BORDER_REFLECT_101, 'rep': cv2.BORDER_REPLICATE, 'const': cv2.BORDER_CONSTANT}[border]
        out = cv2.warpPerspective(self.lv[lvl], Hm, (W, H), flags=cv2.INTER_CUBIC if k > 1.0 else cv2.INTER_LINEAR, borderMode=mode, borderValue=tuple(float(v) for v in fill) if fill is not None else 0)
        return out if self.rgba else out.astype(np.float32)

# ------------------------------------------------------------------ sprites + text
def blit(img, spr, x, y, sx=1.0, sy=1.0, rot=0.0, alpha=1.0, ax=.5, ay=.5):
    if alpha <= 0.002: return
    h, w = spr.shape[:2]; c, s = math.cos(rot), math.sin(rot)
    M = np.array([[c * sx, -s * sy, 0], [s * sx, c * sy, 0]], np.float32); M[:, 2] = np.array([x, y]) - M[:, :2] @ np.array([ax * w, ay * h])
    co = M[:, :2] @ np.array([[0, w, w, 0], [0, 0, h, h]], np.float32) + M[:, 2:3]
    x0, x1 = int(max(0, np.floor(co[0].min()) - 2)), int(min(W, np.ceil(co[0].max()) + 2)); y0, y1 = int(max(0, np.floor(co[1].min()) - 2)), int(min(H, np.ceil(co[1].max()) + 2))
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    wp = cv2.warpAffine(spr, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a = wp[..., 3:4] * alpha; img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + wp[..., :3] * alpha
_SPR = {}
def load_sprite(path, scale=.5, crop=True):
    k = (path, scale)
    if k in _SPR: return _SPR[k]
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)[:, :, [2, 1, 0, 3]]
    if crop: ys, xs = np.nonzero(im[..., 3] > 24); im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    im = cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA).astype(np.float32); im[..., 3] /= 255.; im[..., :3] *= im[..., 3:4]; _SPR[k] = im; return im
def shadow(img, x, y, w, h, a=.45, blur=14):
    pad = int(blur * 3); x0, y0 = int(max(0, x - w - pad)), int(max(0, y - h - pad)); x1, y1 = int(min(W, x + w + pad)), int(min(H, y + h + pad))
    if x1 <= x0 or y1 <= y0: return
    m = np.zeros((y1 - y0, x1 - x0), np.float32); cv2.ellipse(m, (int(x - x0), int(y - y0)), (max(1, int(w)), max(1, int(h))), 0, 0, 360, 1.0, -1, cv2.LINE_AA); m = cv2.GaussianBlur(m, (0, 0), blur) * a
    img[y0:y1, x0:x1] *= (1 - m[..., None])
_FONTS = {}; _TXT = {}
ROLE = {'ui': 'quicksand-latin-500-normal.woff', 'ui_light': 'quicksand-latin-300-normal.woff', 'ui_bold': 'quicksand-latin-600-normal.woff', 'serif': 'cormorant-garamond-latin-500-normal.woff', 'serif_bold': 'cormorant-garamond-latin-600-normal.woff'}
def font(wt, size):
    if wt in ROLE:
        k = (wt, size)
        if k not in _FONTS: _FONTS[k] = ImageFont.truetype(os.path.join(HERE, 'fonts', ROLE[wt]), size)
        return _FONTS[k]
    k = (wt, size)
    if k not in _FONTS:
        for d in FONT_DIRS:
            for nm in (f'Inter-{wt}.otf', f'Inter-{wt}.ttf', f'Inter_{wt}.ttf', 'DejaVuSans-Bold.ttf' if wt in ('ExtraBold', 'Bold') else 'DejaVuSans.ttf'):
                p = os.path.join(d, nm)
                if os.path.exists(p): _FONTS[k] = ImageFont.truetype(p, size); break
            if k in _FONTS: break
        if k not in _FONTS: _FONTS[k] = ImageFont.load_default()
    return _FONTS[k]
def text_spr(txt, wt='SemiBold', size=50, fill=(255, 255, 255), stroke=0, sfill=(0, 0, 0), shad=True):
    k = (txt, wt, size, fill, stroke, sfill, shad)
    if k in _TXT: return _TXT[k]
    f = font(wt, size); pad = 30; bb = f.getbbox(txt, stroke_width=stroke); w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    base = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if shad:
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(sh).text((pad - bb[0] + 2, pad - bb[1] + 4), txt, font=f, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
        base = Image.alpha_composite(base, Image.fromarray(cv2.GaussianBlur(np.array(sh), (0, 0), 3.0)))
    ImageDraw.Draw(base).text((pad - bb[0], pad - bb[1]), txt, font=f, fill=tuple(fill) + (255,), stroke_width=stroke, stroke_fill=tuple(sfill) + (255,))
    a = np.array(base).astype(np.float32); a[..., 3] /= 255.; a[..., :3] *= a[..., 3:4]; _TXT[k] = a; return a
def put_text(img, txt, x, y, alpha=1.0, sc=1.0, rot=0.0, **kw): blit(img, text_spr(txt, **kw), x, y, sc, sc, rot, alpha)

# ------------------------------------------------------------------ drawing + fx helpers
def add_layer(img, lay, glow=0.0, gain=1.0, gblur=14):
    if glow > 0: img += cv2.GaussianBlur(lay, (0, 0), gblur) * glow
    img += lay * gain
def poly_partial(pts, p):
    pts = np.asarray(pts, np.float32)
    if p <= 0 or len(pts) < 2: return pts[:0]
    d = np.r_[0, np.cumsum(np.hypot(*(np.diff(pts, axis=0)).T))]; L = d[-1] * clamp(p); k = int(np.searchsorted(d, L)); out = list(pts[:k])
    if 0 < k < len(pts): t = (L - d[k - 1]) / max(1e-6, d[k] - d[k - 1]); out.append(pts[k - 1] + (pts[k] - pts[k - 1]) * t)
    return np.array(out, np.float32)
def line_layer(pts, color, w, dashed=0):
    lay = np.zeros((H, W, 3), np.float32)
    if len(pts) < 2: return lay
    if not dashed: cv2.polylines(lay, [np.round(np.asarray(pts) * 16).astype(np.int32)], False, color, int(max(1, w)), cv2.LINE_AA, shift=4); return lay
    d = np.r_[0, np.cumsum(np.hypot(*(np.diff(pts, axis=0)).T))]
    for a in np.arange(0, d[-1], dashed * 2):
        i0 = np.searchsorted(d, a); i1 = np.searchsorted(d, min(a + dashed, d[-1])); sg = pts[max(0, i0 - 1):i1 + 1]
        if len(sg) >= 2: cv2.polylines(lay, [np.round(np.asarray(sg) * 16).astype(np.int32)], False, color, int(max(1, w)), cv2.LINE_AA, shift=4)
    return lay
def star(img, x, y, r, a=1.0, rot=0.0, color=(255, 246, 200)):
    if a <= 0 or r < 1: return
    pts = [(x + math.cos(rot + i * math.pi / 4) * (r if i % 2 == 0 else r * .22) * (1 if i % 4 == 0 else .72), y + math.sin(rot + i * math.pi / 4) * (r if i % 2 == 0 else r * .22) * (1 if i % 4 == 0 else .72)) for i in range(8)]
    x0, y0, x1, y1 = int(max(0, x - r - 4)), int(max(0, y - r - 4)), int(min(W, x + r + 4)), int(min(H, y + r + 4))
    if x1 <= x0 or y1 <= y0: return
    m = np.zeros((y1 - y0, x1 - x0), np.float32); cv2.fillPoly(m, [np.round((np.array(pts) - [x0, y0]) * 16).astype(np.int32)], 1.0, cv2.LINE_AA, shift=4)
    g = cv2.GaussianBlur(m, (0, 0), max(1, r * .35)); img[y0:y1, x0:x1] += (m[..., None] * 255 + g[..., None] * np.array(color) * .9) * a
def motion_blur(img, dx, n=13):
    if abs(dx) < .5: return img
    acc = np.zeros_like(img)
    for i in range(n): M = np.array([[1, 0, dx * (i / (n - 1) - .5)], [0, 1, 0]], np.float32); acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return acc / n
def zoom_blur(img, amt, n=9):
    if amt <= .002: return img
    acc = np.zeros_like(img)
    for i in range(n): s = 1 + amt * (i / (n - 1)); M = np.array([[s, 0, W / 2 - s * W / 2], [0, s, H / 2 - s * H / 2]], np.float32); acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return acc / n
def focus_mask(cam, pts, width_px, blur):
    sp = cam.projp(pts); m = np.zeros((H, W), np.float32)
    if len(sp) >= 2: cv2.polylines(m, [np.round(sp).astype(np.int32)], False, 1.0, int(max(2, width_px)), cv2.LINE_AA)
    elif len(sp) == 1: cv2.circle(m, (int(sp[0][0]), int(sp[0][1])), int(max(2, width_px / 2)), 1.0, -1, cv2.LINE_AA)
    return np.clip(cv2.GaussianBlur(m, (0, 0), blur) * 1.8, 0, 1)
def poly_mask(cam, rings, blur=0):
    m = np.zeros((H, W), np.float32)
    for ring in rings:
        sp = cam.projp(ring)
        if len(sp) >= 3: cv2.fillPoly(m, [np.round(sp * 16).astype(np.int32)], 1.0, cv2.LINE_AA, shift=4)
    return cv2.GaussianBlur(m, (0, 0), blur) if blur else m
def spotlight(img, mask, dim, boost, warm=(1.0, .98, .92)):
    g = (dim + (boost - dim) * mask)[..., None]; img *= g; img += mask[..., None] * np.array(warm, np.float32) * 6 * (boost - 1)
def haze(img, pitch, strength=1.0):
    if pitch < .03: return
    gy = np.clip(1 - (np.arange(H) / H) * 1.5, 0, 1) ** 1.6 * clamp(pitch / .6) * .55 * strength
    img[:] = img * (1 - gy[:, None, None]) + np.array([40, 70, 100], np.float32) * gy[:, None, None]
def grade(img, kind, amt=1.0):
    if kind == 'night': img *= (1 - amt) + amt * np.array([.5, .62, 1.0], np.float32)
    elif kind == 'warm': img *= (1 - amt) + amt * np.array([1.06, 1.0, .88], np.float32)
    elif kind == 'cold': img *= (1 - amt) + amt * np.array([.9, .98, 1.08], np.float32)
    elif kind == 'desat': g = img.mean(axis=2, keepdims=True); img[:] = img * (1 - .55 * amt) + g * .55 * amt
    elif kind == 'sepia': g = img.mean(axis=2, keepdims=True); img[:] = img * (1 - amt) + g * np.array([1.12, 1.0, .8], np.float32) * amt
def finish(img, f, t, total, fade_in=.25, fade_out=.45):
    img *= VIG; img += GR[f % 3][..., None]
    img *= sm(0, fade_in, t) * (1 - sm(total - fade_out, total, t)); return np.clip(img, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ premium text chips (slim font, glass pill, dotted outline)
IVORY = (246, 241, 232); SILVER = (206, 214, 224); CHAMP = (222, 205, 176); ROSE = (232, 198, 190); SAGE = (186, 214, 196); ICE = (196, 220, 236)
def chip_spr(txt, wt='ui', size=40, color=IVORY, sub=None, subcolor=SILVER, pad=None, dots=True, glass=(10, 16, 28, 150), accent=None, runs=None):
    k = ('chip', txt, wt, size, color, sub, dots, glass, accent, tuple(map(tuple, [(r[0], tuple(r[1])) for r in runs])) if runs else None)
    if k in _TXT: return _TXT[k]
    f = font(wt, size); bb = f.getbbox(txt); tw, th = bb[2] - bb[0], bb[3] - bb[1]; px_ = pad if pad is not None else int(size * .62); py_ = int(size * .42)
    sw = 0; sh_ = 0
    if sub: f2 = font('ui_light', int(size * .56)); b2 = f2.getbbox(sub); sw, sh_ = b2[2] - b2[0], b2[3] - b2[1]
    w = max(tw, sw) + px_ * 2; h = th + py_ * 2 + (sh_ + int(size * .22) + int(size * .16) if sub else 0); m = 30; S = 2   # supersample 2x for crisp dots
    im = Image.new('RGBA', ((w + m * 2) * S, (h + m * 2) * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = int(min(h / 2, size * .75)) * S
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((m * S + 3 * S, m * S + 6 * S, (m + w) * S + 3 * S, (m + h) * S + 6 * S), r, fill=(0, 0, 0, 120)); sh = sh.filter(ImageFilter.GaussianBlur(7 * S)); im = Image.alpha_composite(im, sh); d = ImageDraw.Draw(im)
    d.rounded_rectangle((m * S, m * S, (m + w) * S, (m + h) * S), r, fill=glass)
    if dots:   # dotted outline just inside the pill
        ins = 5 * S; x0, y0, x1, y1 = m * S + ins, m * S + ins, (m + w) * S - ins, (m + h) * S - ins; rr = max(4, r - ins); step = 9 * S; pts = []
        def arc(cx, cy, a0, a1):
            n = max(3, int(rr * abs(a1 - a0) / step)); return [(cx + rr * math.cos(a0 + (a1 - a0) * i / n), cy + rr * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n)]
        pts += [(x, y0) for x in np.arange(x0 + rr, x1 - rr, step)]; pts += arc(x1 - rr, y0 + rr, -math.pi / 2, 0); pts += [(x1, y) for y in np.arange(y0 + rr, y1 - rr, step)]; pts += arc(x1 - rr, y1 - rr, 0, math.pi / 2)
        pts += [(x, y1) for x in np.arange(x1 - rr, x0 + rr, -step)]; pts += arc(x0 + rr, y1 - rr, math.pi / 2, math.pi); pts += [(x0, y) for y in np.arange(y1 - rr, y0 + rr, -step)]; pts += arc(x0 + rr, y0 + rr, math.pi, 3 * math.pi / 2)
        dc = tuple(accent or color) + (205,)
        for (px, py) in pts: d.ellipse((px - 1.5 * S, py - 1.5 * S, px + 1.5 * S, py + 1.5 * S), fill=dc)
    ty = (m + py_) * S - bb[1] * S
    fbig = ImageFont.truetype(f.path, size * S) if hasattr(f, 'path') else f
    if runs:
        x_ = (m + w / 2) * S - fbig.getlength(txt) / 2
        for rt, rc in runs: d.text((x_, ty), rt, font=fbig, fill=tuple(rc) + (255,)); x_ += fbig.getlength(rt)
    else: d.text(((m + w / 2) * S - (bb[0] + bb[2]) / 2 * S, ty), txt, font=fbig, fill=tuple(color) + (255,))
    if sub: d.text(((m + w / 2) * S - (b2[0] + b2[2]) / 2 * S, ty + (th + int(size * .22)) * S + (th * 0) - b2[1] * S + (bb[1] * S) + 0), sub, font=ImageFont.truetype(f2.path, int(size * .56) * S) if hasattr(f2, 'path') else f2, fill=tuple(subcolor) + (235,))
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS); a = np.array(im).astype(np.float32); a[..., 3] /= 255.; a[..., :3] *= a[..., 3:4]; _TXT[k] = a; return a
def put_chip(img, txt, x, y, alpha=1.0, sc=1.0, rot=0.0, **kw):
    if kw.get('size') is not None: kw['size'] = int(kw['size'] * (W / 1080.0)) if kw.pop('scale_to_frame', True) else kw['size']
    spr = chip_spr(txt, **kw); BOXES.append((x - spr.shape[1] * sc / 2 + 30 * sc, y - spr.shape[0] * sc / 2 + 30 * sc, spr.shape[1] * sc - 60 * sc, spr.shape[0] * sc - 60 * sc, txt)); blit(img, spr, x, y, sc, sc, rot, alpha)
BOXES = []
def check_boxes(t):
    out = []
    for i in range(len(BOXES)):
        for j in range(i + 1, len(BOXES)):
            a, b = BOXES[i], BOXES[j]
            if a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]: out.append((a[4], b[4]))
    return out

def bloom(img, thr=165.0, amt=.28, sigma=14.0):
    """soft film-like bloom from the bright parts (cheap: done at 1/4 resolution)"""
    h, w = img.shape[:2]; sm_ = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA); b = np.clip(sm_ - thr, 0, None)
    b = cv2.GaussianBlur(b, (0, 0), sigma * (w / 1080.0) / 4); img += cv2.resize(b, (w, h), interpolation=cv2.INTER_LINEAR) * amt
