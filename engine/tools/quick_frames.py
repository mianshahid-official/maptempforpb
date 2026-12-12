"""quick.py t1 t2 ... -> renders single frames from scenes.json to /tmp/claude-0/q_<t>.jpg (+ a sheet)"""
import sys, json, cv2, numpy as np
sys.path.insert(0, '../../engine')
from geostory import core, scene
spec = json.load(open('scenes.json')); spec['duration'] = 57.2; core.set_format('9x16', 30); scene.W, scene.H = core.W, core.H
ctx = {'ws': scene.Workspace('.'), 'ship': core.load_sprite('../../engine/geostory/assets/ship.png', .4, crop=False), 'plane': core.load_sprite('../../engine/geostory/assets/plane.png', .4, crop=False)}
ims = []
for a in sys.argv[1:]:
    t = float(a); f = int(round(t * 30)); im = scene.frame_at(spec, f, ctx); cv2.imwrite(f'/tmp/claude-0/q_{a}.jpg', im[:, :, ::-1]); s = cv2.resize(im[:, :, ::-1], (360, 640)); cv2.putText(s, a, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, (255, 255, 255), 2); ims.append(s)
cv2.imwrite('/tmp/claude-0/q_sheet.jpg', np.hstack(ims))
