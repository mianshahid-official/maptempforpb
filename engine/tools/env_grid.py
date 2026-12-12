#!/usr/bin/env python3
"""env_grid.py <env_dir> [view]  -> <env_dir>/<view>_grid.png : floor grid in METERS (x,z) so characters can be placed exactly (walls/furniture respected)."""
import sys, os, json, math, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from geostory.scene import project3d
d = sys.argv[1]; name = sys.argv[2] if len(sys.argv) > 2 else 'main'; spec = json.load(open(os.path.join(d, 'spec.json'))); v = [x for x in spec['views'] if x['name'] == name][0]
img = cv2.imread(os.path.join(d, f'{name}_bg.png' if 'path' not in v else f'{name}_0000_bg.png'))
r = spec.get('room', {}); X = r.get('w', 20) / 2; Z = r.get('d', 20) / 2
for x in np.arange(-math.floor(X), math.floor(X) + .1, 1.0):
    pts = [project3d(v, 0.0, [x, 0, z]) for z in np.linspace(-Z, Z, 30)]; pts = np.array([(p[0], p[1]) for p in pts if p[2] > 0.3], np.int32); cv2.polylines(img, [pts], False, (0, 255, 255) if x == 0 else (255, 255, 0), 2, cv2.LINE_AA)
for z in np.arange(-math.floor(Z), math.floor(Z) + .1, 1.0):
    pts = [project3d(v, 0.0, [x, 0, z]) for x in np.linspace(-X, X, 30)]; pts = np.array([(p[0], p[1]) for p in pts if p[2] > 0.3], np.int32); cv2.polylines(img, [pts], False, (0, 255, 255) if z == 0 else (255, 255, 0), 2, cv2.LINE_AA)
for x in np.arange(-math.floor(X), math.floor(X) + .1, 1.0):
    for z in np.arange(-math.floor(Z), math.floor(Z) + .1, 1.0):
        p = project3d(v, 0.0, [x, 0, z])
        if p[2] > .3 and 0 <= p[0] < img.shape[1] and 0 <= p[1] < img.shape[0]: cv2.putText(img, f'{x:.0f},{z:.0f}', (int(p[0]) + 4, int(p[1]) - 4), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 255), 2, cv2.LINE_AA)
for b in spec.get('blocked', []): print('blocked box x', b[0], b[2], 'z', b[1], b[3])
out = os.path.join(d, f'{name}_grid.png'); cv2.imwrite(out, img); print(out)
