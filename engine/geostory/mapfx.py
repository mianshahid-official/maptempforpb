"""mapfx.py - animated ACTORS (ships, subs, jets, walking characters, flags, props) + FX (explosions, smoke, wakes, trails, ripples, beams, sweeps, snow)
that live in MAP SPACE (lon/lat), scale with the camera, and are stateless functions of time."""
import os, math
import numpy as np, cv2
from . import core as C
from .core import clamp, lerp, sm, e_io, e_out, e_in, e_back, seg, EASE, blit, shadow, load_sprite, line_layer, add_layer, poly_partial, star

AS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
_R = {}
def rnd(seed):
    if seed not in _R: _R[seed] = np.random.default_rng(seed)
    return _R[seed]
def hrand(*a):  # deterministic 0..1 hash
    h = 2166136261
    for v in a: h = ((h ^ int(v * 1000) & 0xffffffff) * 16777619) & 0xffffffff
    return (h % 100000) / 100000.0

# ---------------------------------------------------------------- positions
def seg_pos(keys, t, mp, i0=None):
    ks = keys
    if t <= ks[0]['t']: return np.array(mp.px(ks[0]['lonlat']), float)
    if t >= ks[-1]['t']: return np.array(mp.px(ks[-1]['lonlat']), float)
    for a, b in zip(ks[:-1], ks[1:]):
        if a['t'] <= t <= b['t']:
            u = EASE[b.get('ease', a.get('ease', 'lin'))](seg(t, a['t'], b['t']))
            pa, pb = np.array(mp.px(a['lonlat']), float), np.array(mp.px(b['lonlat']), float)
            if 'via' in b:  # optional bezier control point (lon/lat) for curved routes
                pc = np.array(mp.px(b['via']), float); return (1 - u) ** 2 * pa + 2 * (1 - u) * u * pc + u * u * pb
            return pa + (pb - pa) * u
def actor_px(a, t, mp, actors=None):
    if 'attach' in a and actors is not None:
        par = actors[a['attach']]; p = actor_px(par, t, mp, actors); h = actor_heading(par, t, mp, actors); off = a.get('offset_km', [0, 0]); k = 1.0 / mp.meta.km_per_px(); al, ac = off[0] * k, off[1] * k
        return p + h * al + np.array([-h[1], h[0]]) * ac
    return seg_pos(a['keys'], t, mp)
def actor_heading(a, t, mp, actors=None):
    if 'attach' in a and actors is not None: return actor_heading(actors[a['attach']], t, mp, actors)
    for dt in (.25, .6, 1.2, -.25, -.6, -1.2):
        p0 = actor_px(a, t - abs(dt) if dt > 0 else t, mp, actors); p1 = actor_px(a, t + dt if dt > 0 else t + dt, mp, actors); v = (p1 - p0) if dt > 0 else (p0 - p1)
        if np.hypot(*v) > 1e-3: return v / np.hypot(*v)
    return np.array(a.get('heading', [0.0, -1.0]), float)
def actor_speed(a, t, mp, actors=None):
    p0 = actor_px(a, t - .1, mp, actors); p1 = actor_px(a, t + .1, mp, actors); return np.hypot(*(p1 - p0)) * mp.meta.km_per_px() / .2  # km/s
def actor_state(a, t):
    st = a.get('state', 'idle')
    for k in a.get('keys', []):
        if t >= k['t'] and 'state' in k: st = k['state']
    for k in a.get('states', []):
        if t >= k['t']: st = k['state']
    return st
def visible_alpha(a, t):
    sh = a.get('show');
    if sh is None: ks = a.get('keys'); sh = [ks[0]['t'] - .01, 1e9] if ks else [0, 1e9]
    return e_out(seg(t, sh[0], sh[0] + .35)) * (1 - sm(sh[1] - .35, sh[1], t))

# ---------------------------------------------------------------- soft puffs
_SOFT = None
def soft(img, x, y, r, color, a, additive=False):
    if a <= .003 or r < 1.5: return
    r = float(min(r, 900)); x0, y0, x1, y1 = int(max(0, x - r)), int(max(0, y - r)), int(min(C.W, x + r + 1)), int(min(C.H, y + r + 1))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); d = np.hypot(xx - x, yy - y) / r; w = np.clip(1 - d, 0, 1); w = (w * w * (3 - 2 * w))[..., None] * a
    col = np.array(color, np.float32)
    if additive: img[y0:y1, x0:x1] += w * col
    else: img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - w) + col * w

# ---------------------------------------------------------------- scale helpers
def px_per_km(cam, mp, x, y): return cam.local_scale(x, y) / mp.meta.km_per_px()

# ---------------------------------------------------------------- flags
_FL = {}
def flag_canvas(design, w=300, h=190):
    """RGB flag cloth (the render pipeline is RGB). Designs: uk, ar, sc, ie, is, dk, fo, su, white."""
    k = (design, w, h)
    if k in _FL: return _FL[k]
    c = np.zeros((h, w, 3), np.uint8); WH = (255, 255, 255); LA = cv2.LINE_AA
    if design == 'uk':
        RED, BLU = (200, 16, 46), (1, 33, 105); c[:] = BLU; cv2.line(c, (0, 0), (w, h), WH, 34, LA); cv2.line(c, (0, h), (w, 0), WH, 34, LA); cv2.line(c, (0, 0), (w, h), RED, 12, LA); cv2.line(c, (0, h), (w, 0), RED, 12, LA)
        cv2.rectangle(c, (0, h // 2 - 32), (w, h // 2 + 32), WH, -1); cv2.rectangle(c, (w // 2 - 32, 0), (w // 2 + 32, h), WH, -1); cv2.rectangle(c, (0, h // 2 - 19), (w, h // 2 + 19), RED, -1); cv2.rectangle(c, (w // 2 - 19, 0), (w // 2 + 19, h), RED, -1)
    elif design == 'ar':
        c[:] = (116, 172, 223); c[h // 3:2 * h // 3] = WH; cv2.circle(c, (w // 2, h // 2), h // 9, (246, 180, 14), -1, LA)
        for i in range(16): a_ = i * math.pi / 8; cv2.line(c, (int(w / 2 + math.cos(a_) * h * .12), int(h / 2 + math.sin(a_) * h * .12)), (int(w / 2 + math.cos(a_) * h * .17), int(h / 2 + math.sin(a_) * h * .17)), (246, 180, 14), 3, LA)
    elif design == 'pl': c[:h // 2] = (255, 255, 255); c[h // 2:] = (220, 20, 60)
    elif design == 'sc': c[:] = (0, 94, 184); cv2.line(c, (0, 0), (w, h), WH, 30, LA); cv2.line(c, (0, h), (w, 0), WH, 30, LA)
    elif design == 'ie': c[:, :w // 3] = (22, 155, 98); c[:, w // 3:2 * w // 3] = WH; c[:, 2 * w // 3:] = (255, 136, 62)
    elif design in ('is', 'dk', 'fo'):
        bg, cr, inner = {'is': ((2, 82, 156), WH, (220, 30, 53)), 'dk': ((200, 16, 46), WH, None), 'fo': (WH, (0, 114, 198), (220, 30, 53))}[design]; c[:] = bg; cx_ = int(w * .34)
        cv2.rectangle(c, (0, h // 2 - 26), (w, h // 2 + 26), cr, -1); cv2.rectangle(c, (cx_ - 26, 0), (cx_ + 26, h), cr, -1)
        if inner: cv2.rectangle(c, (0, h // 2 - 13), (w, h // 2 + 13), inner, -1); cv2.rectangle(c, (cx_ - 13, 0), (cx_ + 13, h), inner, -1)
    elif design == 'su':
        c[:] = (204, 0, 0); G = (255, 217, 0); pts = [(int(w * .22 + math.cos(-math.pi / 2 + i * 4 * math.pi / 5) * h * .13), int(h * .27 + math.sin(-math.pi / 2 + i * 4 * math.pi / 5) * h * .13)) for i in range(5)]; cv2.fillPoly(c, [np.array(pts, np.int32)], G, LA)
        cv2.ellipse(c, (int(w * .22), int(h * .56)), (int(h * .13), int(h * .13)), 0, 20, 300, G, 5, LA); cv2.line(c, (int(w * .12), int(h * .72)), (int(w * .33), int(h * .46)), G, 6, LA); cv2.rectangle(c, (int(w * .26), int(h * .42)), (int(w * .34), int(h * .5)), G, -1)
    else: c[:] = (250, 250, 250)
    c = cv2.copyMakeBorder(c, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=(30, 30, 30)); _FL[k] = c.astype(np.float32); return _FL[k]
def draw_flag(img, x, y, hpx, design, rise, t, ph=0.0):
    """pole base at (x,y); hpx pole height; rise 0..1 raises the cloth."""
    if hpx < 6: return
    top = y - hpx; cv2.line(img, (int(x), int(y)), (int(x), int(top)), (235, 235, 235), max(2, int(hpx * .03)), cv2.LINE_AA); cv2.circle(img, (int(x), int(top)), max(2, int(hpx * .035)), (230, 190, 60), -1, cv2.LINE_AA)
    src = flag_canvas(design); fw = int(hpx * .62); fh = int(fw * src.shape[0] / src.shape[1]); cl = cv2.resize(src, (fw, fh), interpolation=cv2.INTER_AREA)
    xs = np.arange(fw, dtype=np.float32); wave = (np.sin(xs / fw * 5.5 - t * 7 + ph) * fh * .055 * (xs / fw)); mx, my = np.meshgrid(xs, np.arange(fh, dtype=np.float32)); my = my - wave[None, :]
    cl = cv2.remap(cl, mx, my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); yc = lerp(y - fh - 2, top + 2, clamp(rise)); x0, y0 = int(x + 2), int(yc)
    shade = (.82 + .18 * np.cos(xs / fw * 5.5 - t * 7 + ph + 1.2))[None, :, None]; cl = cl * shade
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(C.W, x0 + fw), min(C.H, y0 + fh)
    if xb > xa and yb > ya: img[ya:yb, xa:xb] = cl[ya - y0:yb - y0, xa - x0:xb - x0]
    shadow(img, x, y, hpx * .06, hpx * .02, .4, hpx * .02)

# ---------------------------------------------------------------- actors
def actor_label(img, a, t, sx, sy, hpx):
    lb = a.get('label')
    if not lb: return
    sh = a.get('label_show', [a['keys'][0]['t'], 1e9]); al = e_out(seg(t, sh[0], sh[0] + .35)) * (1 - sm(sh[1] - .3, sh[1], t))
    if al > .02: C.put_chip(img, lb, sx, sy - hpx * a.get('label_k', 1.0) - 26 * (C.W / 1080), al, 1.0, 0, size=a.get('label_size', 30), wt='ui', color=C.IVORY)
def draw_vehicle(img, cam, mp, a, t, actors, ctx):
    p = actor_px(a, t, mp, actors); al = visible_alpha(a, t)
    if al <= .01: return
    sx, sy = cam.proj(*p); ppk = px_per_km(cam, mp, *p)
    if not (-300 < sx < C.W + 300 and -300 < sy < C.H + 300): return
    spr = load_sprite(os.path.join(AS, a['asset'] + '.png'), a.get('res', .5), crop=True); L = max(18.0, a.get('length_km', 40) * ppk); sc = L / spr.shape[0]
    h = actor_heading(a, t, mp, actors) if a.get('face', 'auto') == 'auto' else np.array(a['face'], float); q = cam.proj(p[0] + h[0] * 12, p[1] + h[1] * 12); ang = math.atan2(q[1] - sy, q[0] - sx) + math.pi / 2
    sink = a.get('sink'); sk = seg(t, sink[0], sink[1]) if sink else 0.0; roll = 1.0; alpha = al; off = 0.0
    if sk > 0: roll = 1 - .55 * e_in(sk); sc *= (1 - .18 * sk); ang += .35 * e_in(sk); alpha *= 1 - sm(.55, 1.0, sk); off = sk * L * .12
    if a.get('wake', True) and np.hypot(*(actor_px(a, t + .1, mp, actors) - actor_px(a, t - .1, mp, actors))) > 1e-3 and sk < .6:
        trail(img, cam, mp, {'actor': a['id'], 'style': 'wake', 'len': 2.2, 'n': 12, 'width_km': a.get('length_km', 40) * .16}, t, actors, ctx)
    lift = 0.0
    if a.get('alt_keys'):
        ak = a['alt_keys']; lift = ak[0][1] if t <= ak[0][0] else (ak[-1][1] if t >= ak[-1][0] else next(lerp(p0[1], p1[1], e_io(seg(t, p0[0], p1[0]))) for p0, p1 in zip(ak[:-1], ak[1:]) if p0[0] <= t <= p1[0]))
    lp_ = lift * L * .9
    blit(img, spr * np.array([0, 0, 0, .34 * (1 - .35 * min(1, lift * 2))], np.float32), sx + L * .07 + lp_ * .30, sy + L * .09 + lp_ * .18 + off, sc * roll * (1 + lift * .1), sc * (1 + lift * .1), ang, alpha, .5, .5); blit(img, spr, sx, sy + off - lp_, sc * roll, sc, ang, alpha, .5, .5)
    if a.get('rotor'):
        r0, r1 = a['rotor']; spin = clamp(seg(t, r0, r1)); R = L * a.get('rotor_k', .5); cxr, cyr = sx, sy - lp_ - L * .06 * math.cos(ang) * 0
        if spin > .02:
            ph = t * (6 + 22 * spin) * 1.0; th = np.linspace(0, 6.283, 40); lay = np.zeros((C.H, C.W, 3), np.float32); ppk_ = px_per_km(cam, mp, *p)
            ell = lambda rr, a0: (cxr + math.cos(a0) * rr, cyr + math.sin(a0) * rr * max(.35, 1 - cam.pitch * 1.1))
            soft(img, cxr, cyr, R * 1.05, (232, 238, 244), .16 * spin * alpha, False)
            for k_ in range(3):
                a0 = ph + k_ * 2.094; q = np.array([ell(R, a0), ell(R * .12, a0 + 3.14159)], np.float32); cv2.line(lay, tuple(np.int32(q[0])), tuple(np.int32(q[1])), (255, 255, 255), max(2, int(R * .035)), cv2.LINE_AA)
            img += lay * (.55 * spin * alpha)
            cv2.circle(img, (int(cxr), int(cyr)), max(2, int(R * .07)), (60, 66, 74), -1, cv2.LINE_AA)
    if a.get('label'): actor_label(img, a, t, sx, sy, L * .55)
    return sy
def walk_params(a, t, mp, actors, h):
    sp = actor_speed(a, t, mp, actors); moving = sp > a.get('walk_thresh', .6)
    if not moving: return 0.0, 0.0, 0.0, False
    d = 0.0; ph = (hrand(len(a['id']) + sum(map(ord, a['id']))) * 6.28)
    phase = t * a.get('gait', 7.0) + ph; return abs(math.sin(phase)) * .055 * h, math.sin(phase) * .075, 1.0, True
def draw_char(img, cam, mp, a, t, actors, ctx):
    p = actor_px(a, t, mp, actors); al = visible_alpha(a, t)
    if al <= .01: return None
    sx, sy = cam.proj(*p); ppk = px_per_km(cam, mp, *p); h = max(a.get('min_px', 34.0), a.get('size_km', 30) * ppk) if not a.get('fixed_px') else a['fixed_px'] * (C.W / 1080)
    if not (-200 < sx < C.W + 200 and -300 < sy < C.H + 400): return sy
    spr = load_sprite(os.path.join(ctx['ws'].chars, a['char'], actor_state(a, t) + '.png'), .5); f = h / spr.shape[0]
    bob, tilt, _, moving = walk_params(a, t, mp, actors, h); br = math.sin(t * 5 + hrand(sum(map(ord, a['id']))) * 6) * .012; pop = e_back(seg(t, (a.get('show') or [a['keys'][0]['t'] - .01])[0], (a.get('show') or [a['keys'][0]['t'] - .01])[0] + .4)); jump = 0.0
    for j in a.get('jumps', []):
        if j['t'] <= t <= j['t'] + j.get('dur', .5): u = (t - j['t']) / j.get('dur', .5); jump = 4 * j.get('h', .22) * u * (1 - u) * h
    shk = 0.0
    for s_ in a.get('shakes', []):
        if s_['t'] <= t <= s_['t'] + s_['dur']: shk = (1 - (t - s_['t']) / s_['dur'])
    lean = 0.0
    if moving: v = cam.proj(p[0] + actor_heading(a, t, mp, actors)[0] * 10, p[1] + actor_heading(a, t, mp, actors)[1] * 10); lean = .05 * np.sign(v[0] - sx)
    shadow(img, sx, sy - 2, h * .26 * (1 - .25 * jump / max(h, 1)), h * .035, .42 * al, h * .022)
    flip = -1 if (a.get('flip') or (a.get('flip_by_motion') and moving and lean < 0)) else 1
    blit(img, spr, sx + shk * h * .014 * math.sin(t * 60), sy - bob - jump, f * flip * clamp(pop) * (1 - br * .6), f * clamp(pop) * (1 + br) * (1 - .03 * (1 if moving else 0)), tilt + lean + shk * .05 * math.sin(t * 40), al, .5, .935)
    if a.get('label'): actor_label(img, a, t, sx, sy - bob - jump, h * 1.02)
    if moving and a.get('dust', True) and hrand(int(t * 8), len(a['id'])) > .5: soft(img, sx + (hrand(int(t * 8), 3) - .5) * h * .3, sy - 2, h * .09, (200, 190, 170), .22 * al)
    return sy
def draw_prop(img, cam, mp, a, t, actors, ctx):  # upright sprite (crate, ballot box, sheep...)
    p = actor_px(a, t, mp, actors); al = visible_alpha(a, t)
    if al <= .01: return None
    sx, sy = cam.proj(*p); ppk = px_per_km(cam, mp, *p); h = max(a.get('min_px', 24.0), a.get('size_km', 20) * ppk)
    if not (-200 < sx < C.W + 200 and -300 < sy < C.H + 400): return sy
    spr = load_sprite(os.path.join(AS, a['asset'] + '.png'), .5); f = h / spr.shape[0]; bob, tilt, _, moving = walk_params(a, t, mp, actors, h)
    if a.get('grazing') and not moving: bob = abs(math.sin(t * 2.2 + hrand(len(a['id'])) * 6)) * .02 * h; tilt = math.sin(t * 1.3 + hrand(sum(map(ord, a['id']))) * 6) * .03
    if a.get('lift'): sy -= a['lift'] * h
    shadow(img, sx, sy - 2, h * .34, h * .05, .38 * al, h * .03); flip = -1 if a.get('flip') else 1; blit(img, spr, sx, sy - bob, f * flip, f, tilt + a.get('rot', 0), al, .5, a.get('ay', .96)); return sy
def draw_flag_actor(img, cam, mp, a, t, actors, ctx):
    p = actor_px(a, t, mp, actors); al = visible_alpha(a, t)
    if al <= .01: return None
    sx, sy = cam.proj(*p); ppk = px_per_km(cam, mp, *p); hpx = max(40.0, a.get('size_km', 40) * ppk) * clamp(al * 1.5)
    r = e_io(seg(t, a.get('raise', [-1, -1 + 1e-3])[0], a.get('raise', [-1, 0])[1])) if 'raise' in a else 1.0
    draw_flag(img, sx, sy, hpx, a.get('design', 'uk'), r, t, hrand(len(a['id'])) * 3); return sy
def draw_actors(img, cam, mp, shot, t, ctx):
    acts = {a['id']: a for a in shot.get('actors', [])}
    if not acts: return
    order = []
    for a in acts.values():
        k = a.get('kind', 'char')
        if k == 'vehicle': draw_vehicle(img, cam, mp, a, t, acts, ctx)
    for a in acts.values():
        if a.get('kind', 'char') == 'vehicle': continue
        p = actor_px(a, t, mp, acts); order.append((cam.proj(*p)[1], a))
    for sy, a in sorted(order, key=lambda z: z[0]):
        k = a.get('kind', 'char')
        {'char': draw_char, 'prop': draw_prop, 'flag': draw_flag_actor}[k](img, cam, mp, a, t, acts, ctx)
    for a in acts.values():
        for fx in a.get('fx', []):
            if fx['t0'] - .01 <= t <= fx.get('t1', 1e9): fx = dict(fx); fx['actor'] = a['id']; FX[fx['type']](img, cam, mp, fx, t, acts, ctx)

# ---------------------------------------------------------------- fx
def _pos_of(d, mp, acts, t):
    if 'actor' in d and d['actor'] in acts: return actor_px(acts[d['actor']], t, mp, acts)
    return np.array(mp.px(d['lonlat']), float)
def explosion(img, cam, mp, d, t, acts, ctx):
    u = t - d['t0']; dur = d.get('dur', 3.2)
    if u < 0 or u > dur: return
    p = _pos_of(d, mp, acts, d['t0']); sx, sy = cam.proj(*p); R = max(26.0, d.get('size_km', 30) * px_per_km(cam, mp, *p)); style = d.get('style', 'fire'); seed = d.get('seed', 1)
    if style == 'fire':
        fu = u / .75
        if fu < 1:
            for i in range(16):
                a = hrand(seed, i) * 6.28; dd = hrand(seed, i + 40) * R * .75 * e_out(fu); r = R * (.28 + .3 * hrand(seed, i + 9)) * (.5 + .7 * e_out(fu)); col = (255, 150 + 80 * (1 - fu), 40 + 120 * (1 - fu) * hrand(seed, i + 3)); soft(img, sx + math.cos(a) * dd, sy + math.sin(a) * dd * .75 - R * .1 * fu, r, col, (1 - fu) ** .8 * .95, True)
            soft(img, sx, sy, R * .5 * (1 - fu * .4), (255, 240, 200), (1 - fu) * .6, True)
        if u < .7:
            rr = R * 2.2 * e_out(u / .7); lay = np.zeros((C.H, C.W, 3), np.float32); cv2.ellipse(lay, (int(sx), int(sy)), (int(max(2, rr)), int(max(2, rr * .6))), 0, 0, 360, (255, 245, 220), max(2, int(R * .05)), cv2.LINE_AA); img += lay * (1 - u / .7) * .8
            for i in range(10):
                a = hrand(seed, i + 70) * 6.28; r0 = R * .3 + R * 1.4 * e_out(u / .7) * (.6 + hrand(seed, i + 3)); r1 = r0 + R * .35; cv2.line(img, (int(sx + math.cos(a) * r0), int(sy + math.sin(a) * r0 * .7)), (int(sx + math.cos(a) * r1), int(sy + math.sin(a) * r1 * .7)), (255, 210, 120), 2, cv2.LINE_AA)
    col_sm = (46, 46, 52) if style == 'fire' else (196, 180, 150)
    if u > .1:
        for i in range(24 if style == 'fire' else 14):
            st = .1 + hrand(seed, i + 100) * .9; uu = (u - st) / (dur - st)
            if uu < 0 or uu > 1: continue
            sp_ = R * (.28 + .4 * hrand(seed, i + 130)); soft(img, sx + (hrand(seed, i + 160) - .5) * R * .8 + 22 * uu * (1 + hrand(seed, i)) * R / 30, sy - sp_ * 1.6 * e_out(uu) * (1.4 if style == 'fire' else .6) + R * .1, R * (.28 + .6 * uu) * (1 if style == 'fire' else .7), col_sm, .5 * (1 - uu) * (1 if style == 'fire' else .6))
def smoke(img, cam, mp, d, t, acts, ctx):  # lingering rising smoke column from a point/actor
    t0, t1 = d['t0'], d.get('t1', d['t0'] + 6);
    if t < t0: return
    fade = 1 - sm(t1 - 1.0, t1, t);
    for i in range(26):
        per = d.get('life', 2.6); ph = (t - t0 - i * per / 26) % per if t - t0 > i * per / 26 else None
        if ph is None: continue
        uu = ph / per; p = _pos_of(d, mp, acts, t - ph); sx, sy = cam.proj(*p); R = max(12.0, d.get('size_km', 14) * px_per_km(cam, mp, *p))
        soft(img, sx + 26 * uu * R / 20 + (hrand(i, 5) - .5) * R * .5, sy - R * 1.4 * uu * 3 - R * .2, R * (.4 + 1.0 * uu), (52, 52, 58), .6 * (1 - uu) * fade)
def trail(img, cam, mp, d, t, acts, ctx):
    a = acts.get(d.get('actor')); style = d.get('style', 'smoke'); n = d.get('n', 14); L = d.get('len', 1.2)
    if a is None: return
    for i in range(1, n):
        tau = L * i / n; tt = t - tau
        if tt < (a['keys'][0]['t'] if a.get('keys') else 0) or tt > t: continue
        p = actor_px(a, tt, mp, acts); sx, sy = cam.proj(*p); k = i / n; ppk = px_per_km(cam, mp, *p); w = max(3.0, d.get('width_km', 8) * ppk)
        if style == 'smoke': soft(img, sx, sy, w * (.5 + 1.1 * k), (210, 210, 214), .5 * (1 - k))
        elif style == 'wake':
            h = actor_heading(a, tt, mp, acts); q = cam.proj(p[0] - h[1] * 6, p[1] + h[0] * 6); nx, ny = q[0] - sx, q[1] - sy; nn = math.hypot(nx, ny) + 1e-6; nx, ny = nx / nn, ny / nn; sp = w * (.25 + 1.6 * k)
            for sgn in (-1, 1): soft(img, sx + nx * sp * sgn, sy + ny * sp * sgn, w * (.35 + .35 * k), (235, 245, 250), .34 * (1 - k))
            soft(img, sx, sy, w * .45, (235, 245, 250), .22 * (1 - k))
        elif style == 'bubbles': soft(img, sx + (hrand(i, 1) - .5) * w, sy + (hrand(i, 2) - .5) * w, w * .35 * (1 - .5 * k), (200, 235, 255), .5 * (1 - k))
        elif style == 'contrail': soft(img, sx, sy, w * (.4 + .9 * k), (250, 250, 255), .5 * (1 - k))
def ripple(img, cam, mp, d, t, acts, ctx):
    u = (t - d['t0']) / d.get('dur', 2.0)
    if u < 0 or u > 1.0 + 2 * .25: return
    p = _pos_of(d, mp, acts, t); col = tuple(d.get('color', [255, 255, 255])); lay = np.zeros((C.H, C.W, 3), np.float32); k = 1.0 / mp.meta.km_per_px()
    for j in range(d.get('rings', 3)):
        uu = u - j * .25
        if uu < 0 or uu > 1: continue
        r = d.get('radius_km', 40) * k * e_out(uu); th = np.linspace(0, 6.283, 48); pts = np.c_[p[0] + np.cos(th) * r, p[1] + np.sin(th) * r]; sp = cam.projp(pts)
        cv2.polylines(lay, [np.round(sp * 16).astype(np.int32)], True, [c * (1 - uu) * .7 for c in col], max(1, int(2.5 * (C.W / 1080))), cv2.LINE_AA, shift=4)
    add_layer(img, lay, .6, 1.0, 6)
def beam(img, cam, mp, d, t, acts, ctx):
    a = e_out(seg(t, d['t0'], d['t0'] + .5)) * (1 - sm(d.get('t1', 1e9) - .5, d.get('t1', 1e9), t))
    if a <= 0: return
    p = _pos_of(d, mp, acts, t); sx, sy = cam.proj(*p); col = np.array(d.get('color', [255, 220, 120]), np.float32); Hh = d.get('height', .22) * C.H * e_out(seg(t, d['t0'], d['t0'] + .6)); w = d.get('width', .035) * C.W
    x0, x1 = int(max(0, sx - w * 2)), int(min(C.W, sx + w * 2)); y0, y1 = int(max(0, sy - Hh)), int(min(C.H, sy + 6))
    if x1 > x0 and y1 > y0:
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); fall = np.clip(1 - (sy - yy) / max(Hh, 1), 0, 1) ** 1.4; core_ = np.exp(-((xx - sx) / (w * .55)) ** 2); halo = np.exp(-((xx - sx) / (w * 1.6)) ** 2) * .35
        img[y0:y1, x0:x1] += ((core_ + halo) * fall)[..., None] * col * .9 * a
    soft(img, sx, sy, w * 2.2, tuple(col), .6 * a, True)
def sweep(img, cam, mp, d, t, acts, ctx):
    rings = [r for poly in mp.region_rings(d['region']) for r in poly] if 'region' in d else [mp.pxs(d['polyline'])]
    a = sm(d['t0'], d['t0'] + .6, t) * (1 - sm(d.get('t1', 1e9) - .6, d.get('t1', 1e9), t))
    if a <= 0 or not rings: return
    col = tuple(d.get('color', [255, 235, 190])); base = np.zeros((C.H, C.W, 3), np.float32); hot = np.zeros((C.H, C.W, 3), np.float32); per = d.get('period', 2.6); ph = ((t - d['t0']) / per) % 1.0; k = C.W / 1080.0
    for r in sorted(rings, key=len, reverse=True)[:d.get('max_rings', 4)]:
        closed = np.vstack([r, r[:1]]) if d.get('closed', True) else r; sp = cam.projp(closed)
        if len(sp) < 3: continue
        sp = cv2.approxPolyDP(sp.reshape(-1, 1, 2).astype(np.float32), 1.2 * k, False).reshape(-1, 2)
        cv2.polylines(base, [np.round(sp * 16).astype(np.int32)], False, [c * .42 for c in col], max(1, int(2 * k)), cv2.LINE_AA, shift=4)
        dd = np.r_[0, np.cumsum(np.hypot(*np.diff(sp, axis=0).T))]; Lt = dd[-1]
        if Lt < 40: continue
        for off in (0.0, .5):
            s0 = ((ph + off) % 1.0) * Lt; s1 = s0 + Lt * .14; idx = np.nonzero((dd >= s0) & (dd <= s1))[0]
            if len(idx) >= 2: cv2.polylines(hot, [np.round(sp[idx] * 16).astype(np.int32)], False, col, max(2, int(d.get('width', 3) * 1.4 * k)), cv2.LINE_AA, shift=4)
    img += base * a; add_layer(img, hot * a, .7, 1.0, max(4, int(6 * k)))
def muzzle(img, cam, mp, d, t, acts, ctx):
    p = _pos_of(d, mp, acts, t); sx, sy = cam.proj(*p); R = max(7.0, d.get('size_km', 5) * px_per_km(cam, mp, *p)); n = d.get('count', 6); per = d.get('per', .22)
    for i in range(n):
        u = (t - d['t0'] - i * per) / .13
        if 0 <= u <= 1:
            ox = (hrand(i, 3) - .5) * R * 8 * d.get('spread', 1); oy = (hrand(i, 4) - .5) * R * 3; soft(img, sx + ox, sy + oy, R * (1.4 - .5 * u), (255, 230, 150), 1 - u, True); soft(img, sx + ox, sy + oy, R * .5, (255, 255, 255), 1 - u, True)
            soft(img, sx + ox + R * .8, sy + oy - R, R * .9, (170, 170, 175), .4 * (1 - u))
def snow(img, cam, mp, d, t, acts, ctx):
    a = sm(d['t0'], d['t0'] + .8, t) * (1 - sm(d.get('t1', 1e9) - .8, d.get('t1', 1e9), t)); n = d.get('count', 160)
    for i in range(n):
        z = .4 + .6 * hrand(i, 7); x = (hrand(i, 1) * 1.3 * C.W + t * d.get('wind', 120) * z * (C.W / 1080)) % (C.W * 1.3) - C.W * .15; y = (hrand(i, 2) * C.H + t * 160 * z * (C.H / 1920)) % C.H
        r = (1.2 + 3.2 * z) * (C.W / 1080); cv2.circle(img, (int(x), int(y)), max(1, int(r)), (240, 246, 255), -1, cv2.LINE_AA) if a > .05 and hrand(i, 5) < a else None

def zone(img, cam, mp, d, t, acts, ctx):
    """pulsing claim/exclusion zone: growing circle (radius_km) with soft tint, travelling dashes and an outward pulse"""
    t0, t1 = d['t0'], d.get('t1', d['t0'] + 6); a = e_out(seg(t, t0, t0 + .9)) * (1 - sm(t1 - .6, t1, t))
    if a <= .01: return
    p = _pos_of(d, mp, acts, t); col = np.array(d.get('color', [236, 232, 220]), np.float32); k = 1.0 / mp.meta.km_per_px(); rad = d.get('radius_km', 22) * k * e_out(seg(t, t0, t0 + 1.0))
    n = 160; th = np.linspace(0, 6.2832, n); pts = np.c_[p[0] + np.cos(th) * rad, p[1] + np.sin(th) * rad]; sp = cam.projp(pts)
    m = np.zeros((C.H, C.W), np.uint8); cv2.fillPoly(m, [np.round(sp * 16).astype(np.int32)], 255, cv2.LINE_AA, shift=4); mf = cv2.GaussianBlur(m, (0, 0), 6).astype(np.float32)[..., None] / 255.0
    img[:] = img * (1 - mf * d.get('fill_a', .16) * a) + col * mf * d.get('fill_a', .16) * a
    lay = np.zeros((C.H, C.W, 3), np.float32); dash = max(10, int(26 * C.W / 1080)); ph = (t - t0) * d.get('speed', 40) * C.W / 1080
    for i in range(0, n, 2):
        j = (i + int(ph / 6)) % n; seg_ = np.array([sp[j], sp[(j + 1) % n]]); 
        if (i // 3) % 2 == 0: cv2.line(lay, tuple(np.int32(seg_[0])), tuple(np.int32(seg_[1])), tuple(float(c) for c in col), max(2, int(3 * C.W / 1080)), cv2.LINE_AA)
    add_layer(img, lay * a, .8, 1.0, 5)
    u = ((t - t0) * .55) % 1.0; sp2 = cam.projp(np.c_[p[0] + np.cos(th) * rad * (.55 + .45 * u), p[1] + np.sin(th) * rad * (.55 + .45 * u)]); lay2 = np.zeros((C.H, C.W, 3), np.float32)
    cv2.polylines(lay2, [np.round(sp2 * 16).astype(np.int32)], True, [float(c) * (1 - u) * .5 for c in col], max(1, int(2 * C.W / 1080)), cv2.LINE_AA, shift=4); add_layer(img, lay2 * a, .6, 1.0, 4)
def swell(img, cam, mp, d, t, acts, ctx):
    """sea swell around a rock: soft continuous foam rings travelling inward + spray puffs at the crash"""
    t0, t1 = d['t0'], d.get('t1', d['t0'] + 6); a = sm(t0, t0 + .5, t) * (1 - sm(t1 - .5, t1, t))
    if a <= .01: return
    p = _pos_of(d, mp, acts, t); k = 1.0 / mp.meta.km_per_px(); R0 = d.get('radius_km', .02) * k; per = d.get('period', 2.2); n = 140; th = np.linspace(0, 6.2832, n, endpoint=False); lay = np.zeros((C.H, C.W), np.float32); kk = C.W / 1080.0; rings = d.get('rings', 3)
    for j in range(rings):
        u = ((t - t0) / per + j / rings) % 1.0; rr = R0 * (2.7 - 1.7 * e_out(u)); wob = 1 + .09 * np.sin(th * 3 + j * 1.7 + t * .5) + .05 * np.sin(th * 7 + j)
        sp = cam.projp(np.c_[p[0] + np.cos(th) * rr * wob, p[1] + np.sin(th) * rr * wob]); al = max(0.0, math.sin(u * 3.1416)) ** 1.1
        gain = np.clip(.45 + .55 * np.sin(th * 5 + j * 2.1 + t * 1.1), 0, 1)   # foam thicker in some directions, never dotted
        for i in range(n): cv2.line(lay, tuple(np.int32(sp[i])), tuple(np.int32(sp[(i + 1) % n])), float(al * gain[i]), max(2, int(d.get('width', 5) * kk * (1.3 - .8 * u))), cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 2.0 * kk); img += lay[..., None] * np.array([225, 240, 246], np.float32) * (.75 * a)
    if d.get('spray', True):
        rpx = d.get('radius_km', .02) * px_per_km(cam, mp, *p)
        for j in range(rings):
            u = ((t - t0) / per + j / rings) % 1.0
            if .72 < u < .95:
                for q in range(8): ang = hrand(q, j, int((t - t0) / per + j / rings)) * 6.28; sx_, sy_ = cam.proj(p[0] + math.cos(ang) * R0 * 1.05, p[1] + math.sin(ang) * R0 * 1.05); soft(img, sx_, sy_ - (u - .72) * rpx * 1.8, max(5.0, rpx * .15), (242, 249, 251), .55 * a * (1 - (u - .72) / .23), False)
def downwash(img, cam, mp, d, t, acts, ctx):
    t0, t1 = d['t0'], d.get('t1', d['t0'] + 4); a = sm(t0, t0 + .5, t) * (1 - sm(t1 - .5, t1, t))
    if a <= .01: return
    p = _pos_of(d, mp, acts, t); k = 1.0 / mp.meta.km_per_px(); R = d.get('radius_km', .03) * k; lay = np.zeros((C.H, C.W, 3), np.float32); th = np.linspace(0, 6.2832, 60)
    for j in range(4):
        u = ((t - t0) * 1.8 + j * .25) % 1.0; rr = R * (.25 + 1.3 * u); sp = cam.projp(np.c_[p[0] + np.cos(th) * rr, p[1] + np.sin(th) * rr])
        cv2.polylines(lay, [np.round(sp * 16).astype(np.int32)], True, (230, 244, 250), max(1, int(2 * C.W / 1080)), cv2.LINE_AA, shift=4); img += lay * (1 - u) * .5 * a; lay[:] = 0

_ASHP = {}
def ash(img, cam, mp, d, t, acts, ctx):
    """a country dissolving into glowing ash/embers (or, with reverse:true, embers gathering back): particles seeded inside a lon/lat polygon"""
    t0, dur = d['t0'], d.get('dur', 3.0)
    if t < t0 or t > t0 + dur + 2.2: return
    key = (id(d), len(d.get('polygons', [])))
    if key not in _ASHP:
        rings = [mp.pxs(p) for p in d['polygons']]; allp = np.vstack(rings); x0, y0 = allp.min(axis=0); x1, y1 = allp.max(axis=0); sc_ = 400.0 / max(x1 - x0, y1 - y0); mk = np.zeros((int((y1 - y0) * sc_) + 2, int((x1 - x0) * sc_) + 2), np.uint8)
        for r in rings: cv2.fillPoly(mk, [np.round((r - [x0, y0]) * sc_).astype(np.int32)], 255)
        if d.get('land_only', True):
            lm = mp.land_plate().lv[0][..., 0] if hasattr(mp.land_plate(), 'lv') else None
        ys, xs = np.nonzero(mk); rr = np.random.default_rng(d.get('seed', 3)); idx = rr.choice(len(xs), min(len(xs), d.get('count', 260)), replace=False); pts = np.c_[xs[idx] / sc_ + x0, ys[idx] / sc_ + y0]
        if d.get('land_only', True):
            L = mp.land_plate().lv[0]; keep = [i for i, (px_, py_) in enumerate(pts) if 0 <= int(py_) < L.shape[0] and 0 <= int(px_) < L.shape[1] and L[int(py_), int(px_)].max() > .5]; pts = pts[keep] if keep else pts
        _ASHP[key] = pts
    pts = _ASHP[key]; col = np.array(d.get('color', [255, 214, 140]), np.float32); k = 1.0 / mp.meta.km_per_px(); rev = d.get('reverse', False)
    for i, p in enumerate(pts):
        st = hrand(i, 11) * dur * .75; life = 1.3 + 1.2 * hrand(i, 12); u = (t - t0 - st) / life
        if rev: u = 1 - u
        if u <= 0 or u >= 1: continue
        wind = np.array([hrand(i, 13) * .6 + .3, -(hrand(i, 14) * .9 + .3)]) * d.get('drift_km', 90) * k; sw = np.array([math.sin(t * 1.3 + i), math.cos(t * 1.1 + i * .7)]) * 8 * k
        pp = p + wind * u * u + sw * u; sx, sy = cam.proj(*pp); r = max(2.5 * C.K, (4 + 5 * hrand(i, 15)) * C.K * (1 - .55 * u)); al = (math.sin(u * 3.1416) ** .8) * d.get('alpha', .85)
        soft(img, sx, sy, r * 2.4, tuple(col), al * .5, True); soft(img, sx, sy, r * .8, (255, 248, 230), al, True)

def confetti(img, cam, mp, d, t, acts, ctx):
    """celebration: small gold / white / red paper pieces falling and fluttering around a point (screen-space particles)"""
    t0, dur = d['t0'], d.get('dur', 2.5)
    if t < t0 or t > t0 + dur + 1.5: return
    p = _pos_of(d, mp, acts, t); sx0, sy0 = cam.proj(*p); kk = C.K; cols = [(255, 214, 120), (255, 255, 255), (240, 70, 90), (255, 190, 70)]
    for i in range(d.get('count', 90)):
        st = hrand(i, 21) * dur * .5; u = (t - t0 - st) / (1.6 + hrand(i, 22))
        if u <= 0 or u >= 1: continue
        ang = hrand(i, 23) * 6.283; spd = (160 + 360 * hrand(i, 24)) * kk; x = sx0 + math.cos(ang) * spd * u * .9 + math.sin(t * 5 + i) * 14 * kk; y = sy0 - 220 * kk * math.sin(u * 1.57) + (700 * kk) * u * u + math.sin(ang) * spd * .25 * u
        w_ = (5 + 5 * hrand(i, 25)) * kk; h_ = w_ * (.35 + .65 * abs(math.cos(t * 9 + i))); col = np.array(cols[i % 4], np.float32); al = (1 - u) ** .6 * .9
        x0, x1, y0, y1 = int(max(0, x - w_)), int(min(C.W, x + w_)), int(max(0, y - h_)), int(min(C.H, y + h_))
        if x1 > x0 and y1 > y0: img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - al) + col * al
def spark_text(img, cam, mp, d, t, acts, ctx): pass
FX = {'confetti': confetti, 'ash': ash, 'zone': zone, 'swell': swell, 'downwash': downwash, 'explosion': explosion, 'smoke': smoke, 'trail': trail, 'ripple': ripple, 'beam': beam, 'sweep': sweep, 'muzzle': muzzle, 'snow': snow}
def draw_fx_below(img, cam, mp, shot, t, ctx):
    acts = {a['id']: a for a in shot.get('actors', [])}
    for d in shot.get('fx', []):
        if d['type'] in ('ripple', 'sweep') and d['t0'] - .02 <= t <= d.get('t1', d['t0'] + d.get('dur', 6.0) + 6): FX[d['type']](img, cam, mp, d, t, acts, ctx)
def draw_fx(img, cam, mp, shot, t, ctx):
    acts = {a['id']: a for a in shot.get('actors', [])}
    for d in shot.get('fx', []):
        if d['t0'] - .02 <= t <= d.get('t1', d['t0'] + d.get('dur', 6.0) + 6): FX[d['type']](img, cam, mp, d, t, acts, ctx)

# ---------------------------------------------------------------- ocean life: shimmer, sun glints, drifting cloud shadows, tilt-shift
_NZ = None
def _noise_tile():
    global _NZ
    if _NZ is None:
        r = np.random.default_rng(5); acc = np.zeros((256, 256), np.float32)
        for o, amp in ((8, 1.0), (16, .6), (32, .35), (64, .2)):
            g = r.standard_normal((o, o)).astype(np.float32); big = np.tile(g, (3, 3)); acc += amp * cv2.resize(big, (768, 768), interpolation=cv2.INTER_CUBIC)[256:512, 256:512]
        _NZ = ((acc - acc.min()) / (acc.max() - acc.min())).astype(np.float32)
    return _NZ
_LANDM = {}
def ocean_life(img, cam, mp, t, strength=1.0):
    key = id(mp)
    if key not in _LANDM:
        im = cv2.imread(os.path.join(os.path.dirname(mp.meta.__dict__.get('_path', '')) , 'x')) if False else None
        _LANDM[key] = mp.land_plate()
    lp = _LANDM[key]; m = lp.render(cam, 'const', (0, 0, 0))[..., 0] / 255.0; water = np.clip(1 - m * 1.6, 0, 1)
    nz = _noise_tile(); yy, xx = C.yy, C.xx; k = C.W / 1080.0
    def layer(sc, vx, vy, ang=0.0): return cv2.remap(nz, (xx * sc / k + t * vx) % 256, (yy * sc / k + t * vy) % 256, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    n1 = layer(.35, 9.0, 5.0); n2 = layer(.9, -6.0, 11.0); g = n1 * n2
    shade = 1 + (.045 * (n1 - .5) + .035 * (n2 - .5)) * strength  # very soft swell shading only - NO glints (they read as stains/spots)
    img *= (1 + (shade - 1) * water)[..., None]
def cloud_shadows(img, cam, mp, t, amt=.20):
    from . import clouds as CL
    L = CL.layers(100)[1]; n = L.shape[0]; scale = 1.15 / mp.meta.km_per_px() * 0 + 1.0  # layer px -> plate px (about 1200 km wide)
    kmpp = mp.meta.km_per_px(); S = (1500.0 / kmpp) / n  # layer spans ~1500 km
    drift = t * 18.0 / kmpp
    M = cam.M() @ np.array([[S, 0, -drift], [0, S, drift * .3], [0, 0, 1]], np.float64)
    a = cv2.warpPerspective(L[..., 3], M, (C.W, C.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    img *= (1 - amt * a)[..., None]
def tilt_shift(img, cam, strength=1.0):
    if cam.pitch < .18: return
    amt = clamp((cam.pitch - .18) / .3) * strength; yc = C.H * .52; m = np.clip((np.abs(C.yy - yc) / C.H - .22) * 3.4, 0, 1) * amt
    bl = cv2.GaussianBlur(img, (0, 0), 5.5 * C.W / 1080); img[:] = img * (1 - m[..., None]) + bl * m[..., None]
