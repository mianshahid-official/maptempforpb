#!/usr/bin/env python3
"""check_frames.py <project_dir> t1 t2 t3 ...   -> renders those seconds at full quality into <project>/check.jpg (contact sheet) - fast way to inspect shots."""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from geostory import core, scene
root = os.path.abspath(sys.argv[1]); spec = json.load(open(os.path.join(root, 'scenes.json'))); spec['duration'] = 999; core.set_format(spec['format'], spec.get('fps', 30)); scene.W, scene.H = core.W, core.H
ctx = {'ws': scene.Workspace(root), 'ship': core.load_sprite(os.path.join(core.HERE, 'assets/ship.png'), .4, crop=False), 'plane': core.load_sprite(os.path.join(core.HERE, 'assets/plane.png'), .5, crop=False)}
ts = [float(x) for x in sys.argv[2:]]; ims = []; th = 640; tw = int(th * core.W / core.H)
for t in ts:
    im = scene.frame_at(spec, int(round(t * spec.get('fps', 30))), ctx); im = cv2.putText(np.ascontiguousarray(im), f'{t:.1f}s', (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (255, 255, 0), 3); ims.append(cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA))
cols = min(len(ims), max(2, 1900 // tw)); rows = (len(ims) + cols - 1) // cols; sh = np.zeros((rows * th, cols * tw, 3), np.uint8)
for i, im in enumerate(ims): sh[(i // cols) * th:(i // cols + 1) * th, (i % cols) * tw:(i % cols + 1) * tw] = im
out = os.path.join(root, 'check.jpg'); cv2.imwrite(out, sh[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); print(out)
