import sys, json, time, cv2, numpy as np
sys.path.insert(0, '../../engine')
from geostory import core, scene
ss = float(sys.argv[1]); spec = json.load(open('scenes.json')); spec['duration'] = 70.2; core.set_format('9x16', 30, ss); scene.W, scene.H = core.W, core.H; scene.K = core.K
ctx = {'ws': scene.Workspace('.'), 'ship': core.load_sprite('../../engine/geostory/assets/ship.png', .4, crop=False), 'plane': core.load_sprite('../../engine/geostory/assets/plane.png', .4, crop=False)}
for t in [float(a) for a in sys.argv[2:]]:
    t0 = time.time(); im = scene.frame_at(spec, int(t * 30), ctx); print(t, round(time.time() - t0, 2), 's', im.shape)
    if len(sys.argv) < 5: cv2.imwrite(f'/tmp/claude-0/ss_{ss}_{t}.jpg', cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_AREA)[:, :, ::-1])
