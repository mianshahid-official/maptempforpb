#!/usr/bin/env python3
"""thumbnail.py thumb.json out.jpg  - fresh thumbnail built with the engine (never a video screenshot). Format follows the video:
   "format": "9x16" -> 1080x1920   |   "16x9" -> 1280x720
thumb.json = {"workspace": ABS path, "format": "9x16", "t": 0.5, "shot": {map/env shot, t0=0,t1=1}, "characters":[{"id","state","x","y","h","flip"}],
  "text": {"words": ["WAR", "OVER", "ISLANDS"], "highlight": ["ISLANDS"], "pos": "top"|"bottom", "size": 120}   # 2-3 words only
  "badge": {"text": "1982", "x": .5, "y": .62}, "tint": [1,1,1]}"""
import sys, os, json, math
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from geostory import core, scene
from geostory.core import *
import geostory.core as C
spec = json.load(open(sys.argv[1])); out = sys.argv[2]; fmt = spec.get('format', '16x9')
core.FMT['t169'] = (1280, 720); core.FMT['t916'] = (1080, 1920); core.set_format('t169' if fmt == '16x9' else 't916'); scene.W, scene.H = core.W, core.H; W, H = core.W, core.H
ws = scene.Workspace(spec['workspace']); ctx = {'ws': ws, 'ship': load_sprite(os.path.join(core.HERE, 'assets/ship.png'), .4, crop=False), 'plane': load_sprite(os.path.join(core.HERE, 'assets/plane.png'), .5, crop=False)}
shot = spec['shot']; shot.setdefault('t0', 0); shot.setdefault('t1', 1); shot.setdefault('tilt_shift', 0)
img = scene.render_shot(shot, spec.get('t', .5), ctx).astype(np.float32); img *= np.array(spec.get('tint', [1.18, 1.18, 1.18]), np.float32)
g = img.mean(axis=2, keepdims=True); img = np.clip(g + (img - g) * 1.22, 0, 255)
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32); vg = 1 - .5 * np.clip(np.hypot((xx_ - W / 2) / (W * .62), (yy_ - H / 2) / (H * .6)) - .38, 0, 1) ** 1.2; img *= vg[..., None]
for c in spec.get('characters', []):   # outlined + glowing characters
    spr = load_sprite(os.path.join(ws.chars, c['id'], c.get('state', 'idle') + '.png'), .5); h = c.get('h', .55) * H; f = h / spr.shape[0]; x = c.get('x', .5) * W; y = c.get('y', 1.0) * H + 6
    a = spr[..., 3]; big = cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_LINEAR); k = max(3, int(h * .011)); out_a = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
    if c.get('flip'): out_a = out_a[:, ::-1]
    oh, ow = out_a.shape; x0, y0 = int(x - ow / 2), int(y - oh * .935); m = np.zeros((H, W), np.float32); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + ow), min(H, y0 + oh)
    if xb > xa and yb > ya: m[ya:yb, xa:xb] = out_a[ya - y0:yb - y0, xa - x0:xb - x0]
    img += cv2.GaussianBlur(m, (0, 0), h * .03)[..., None] * np.array([240, 228, 205], np.float32) * .28; img *= (1 - .4 * cv2.GaussianBlur(np.roll(m, (int(h * .02), int(h * .02)), (0, 1)), (0, 0), h * .02)[..., None]); img[:] = img * (1 - m[..., None]) + np.array([248, 244, 236], np.float32) * m[..., None]
    blit(img, spr, x, y, f * (-1 if c.get('flip') else 1), f, c.get('rot', 0.0), 1.0, .5, .935)
tx = spec.get('text')
if tx:
    words = tx['words']; assert 1 <= len(words) <= 3, 'thumbnail text must be 2-3 words'; hl = [w.upper() for w in tx.get('highlight', [])]; size = int(tx.get('size', 118) * (W / 1080.0 if fmt == '9x16' else W / 1280.0 * 1.0))
    runs = []; 
    for i, w in enumerate(words): runs.append((w.upper() + (' ' if i < len(words) - 1 else ''), C.CHAMP if w.upper() in hl else C.IVORY))
    full = ''.join(r[0] for r in runs); y = H * (.1 if tx.get('pos', 'top') == 'top' else .9)
    if fmt == '9x16' and len(words) == 3 and tx.get('stack', True):   # stack: first two words / last word
        l1 = ' '.join(words[:2]).upper() + ' '; l2 = words[2].upper(); r1 = [(w.upper() + ' ', C.CHAMP if w.upper() in hl else C.IVORY) for w in words[:2]]; r2 = [(l2, C.CHAMP if l2 in hl else C.IVORY)]
        put_chip(img, l1, W / 2, y - size * .62, 1, 1, 0, size=size, wt='serif_bold', runs=r1, scale_to_frame=False); put_chip(img, l2, W / 2, y + size * .72, 1, 1, 0, size=size, wt='serif_bold', runs=r2, scale_to_frame=False)
    else: put_chip(img, full, W / 2, y, 1, 1, 0, size=size, wt='serif_bold', runs=runs, scale_to_frame=False)
bd = spec.get('badge')
if bd: put_chip(img, bd['text'], bd['x'] * W, bd['y'] * H, 1, 1, 0, size=int(bd.get('size', 60) * W / 1080), wt='ui_bold', color=C.IVORY, scale_to_frame=False)
res = np.clip(img, 0, 255).astype(np.uint8); res = cv2.addWeighted(res, 1.18, cv2.GaussianBlur(res, (0, 0), 3), -.18, 0)
cv2.imwrite(out, res[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94]); print('thumbnail', fmt, '->', out, res.shape[1], 'x', res.shape[0], os.path.getsize(out) // 1024, 'KB')
