"""clouds.py - procedural volumetric-look cloud layers (RGBA float) + parallax compositing. No external assets."""
import os, math, numpy as np, cv2
from . import core
def _fbm(rng, n, base, octs, gain=.5):
    acc = np.zeros((n, n), np.float32); amp = 1.0; tot = 0.0; f = base
    for _ in range(octs): g = rng.standard_normal((int(f) + 3, int(f) + 3)).astype(np.float32); acc += amp * cv2.resize(g, (n, n), interpolation=cv2.INTER_CUBIC); tot += amp; amp *= gain; f *= 2
    acc /= tot; return (acc - acc.min()) / (acc.max() - acc.min() + 1e-9)
def make_layer(seed, n=1536, cov=.5, base=2.2, wamt=90, blur=9, strength=.85):
    rng = np.random.default_rng(seed); nz = _fbm(rng, n, base, 5); wx = (_fbm(rng, n, 2, 3) - .5) * wamt * 2; wy = (_fbm(rng, n, 2, 3) - .5) * wamt * 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); nz = cv2.remap(nz, xx + wx, yy + wy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); nz = (nz - nz.min()) / (nz.max() - nz.min())
    d = np.clip((nz - (1 - cov)) / .42, 0, 1); d = d * d * (3 - 2 * d); wisp = _fbm(rng, n, base * 4, 4); d = np.clip(d * (.7 + .6 * wisp), 0, 1); d = cv2.GaussianBlur(d, (0, 0), blur)
    hh = cv2.GaussianBlur(nz * d, (0, 0), 22); gy, gx = np.gradient(hh); lit = np.clip(.5 + (gx + gy) * 95, 0, 1); core_ = cv2.GaussianBlur(d, (0, 0), 40); t = np.clip(.3 + .6 * lit - .35 * core_ + .12 * wisp, 0, 1)[..., None]
    rgb = np.array([148, 168, 184], np.float32) * (1 - t) + np.array([236, 241, 246], np.float32) * t; a = np.clip(d * strength, 0, .9).astype(np.float32)
    return np.dstack([rgb, a]).astype(np.float32)
_LAY = {}
def layers(seed=100):
    if seed not in _LAY: _LAY[seed] = [make_layer(seed, cov=.56, base=1.9, strength=.88), make_layer(seed + 1, cov=.42, base=3.6, wamt=60, blur=6, strength=.66), make_layer(seed + 2, cov=.32, base=6.0, wamt=40, blur=4, strength=.5)]
    return _LAY[seed]
def apply(img, cam, spec, t, ref):
    """Clouds live between camera and ground: fade in/out, parallax (front layers move more), soft shadows. ref = camera at spec['t0']."""
    t0, t1 = spec['t0'], spec['t1']; fade = core.sm(t0, t0 + spec.get('fade_in', .4), t) * (1 - core.sm(t1 - spec.get('fade_out', 1.0), t1, t)); fade *= spec.get('cover', 1.0)
    if fade <= .003: return
    L = layers(spec.get('seed', 100)); n = L[0].shape[0]; base = 1.7 * max(core.W, core.H) / n; d = np.array(cam.proj(ref.cx, ref.cy)) - np.array(ref.anchor); zr = (cam.s / ref.s)
    for k, (par, drift) in enumerate(((1.15, 22), (1.45, 50), (1.9, 90))):
        sc = base * (1.0 + .25 * k) * zr ** (.55 * par); cx_ = n / 2 - d[0] * par / sc - t * drift * spec.get('drift', 1.0) / sc * 1.0; cy_ = n / 2 - d[1] * par / sc + t * drift * .25 * spec.get('drift', 1.0) / sc
        M = np.array([[sc, 0, core.W / 2 - cx_ * sc], [0, sc, core.H / 2 - cy_ * sc]], np.float32); wp = cv2.warpAffine(L[k], M, (core.W, core.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        a = wp[..., 3:4] * fade * (1.0 if k < 2 else .8)
        if k == 0: sh = cv2.GaussianBlur(a[..., 0], (0, 0), 9); sh = np.roll(sh, (int(36 * min(sc, 2.4)), int(24 * min(sc, 2.4))), (0, 1)); img *= (1 - .28 * sh[..., None])
        img[:] = img * (1 - a) + wp[..., :3] * a
