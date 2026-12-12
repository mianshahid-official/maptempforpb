#!/usr/bin/env python3
"""selftest.py - proves the whole pipeline works on THIS machine (plate -> 3D env -> character -> 2-format preview) and measures speed."""
import os, sys, json, time, subprocess, shutil
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); E = os.path.join(ROOT, 'engine'); W = os.path.join(ROOT, 'workspace', '_selftest'); shutil.rmtree(W, ignore_errors=True)
for d in ('plates', 'envs/room', 'characters'): os.makedirs(os.path.join(W, d), exist_ok=True)
def run(cmd, **kw):
    t = time.time(); r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode: print('FAILED:', ' '.join(cmd), '\n', r.stdout[-1500:], r.stderr[-1500:]); sys.exit(1)
    return time.time() - t, r.stdout
res = {}
res['plate_s'], out = run([sys.executable, os.path.join(E, 'geo/build_plate.py'), '--name', 'st', '--bbox', '-62.4', '-53.0', '-57.2', '-50.6', '--biome', 'tundra', '--water', 'cold', '--width', '1400', '--out', os.path.join(W, 'plates')]); res['map_tier'] = [l for l in out.splitlines() if l.startswith('tier:')][0]
env = {"kind": "room", "room": {"w": 8, "d": 6, "h": 3.6, "wall": "panel", "wallColor": 0x7a4e2e, "floor": "parquet", "ceiling": "beams"}, "windows": [{"wall": "back", "x": 0, "w": 2.2, "h": 2.0, "y": 0.9, "view": {"sky": "day", "view": "sea"}}], "props": [{"type": "desk", "pos": [0, 0, -1.6], "layer": "fg"}, {"type": "globe", "pos": [-2, 0, -1.5]}], "fg_z": -1.0,
       "views": [{"name": "main", "pos": [0, 1.7, 4.4], "look": [0, 1.2, -2], "fov": 38, "width": 960, "height": 540}], "walkable": [[-3, -1, 3, 3]]}
json.dump(env, open(os.path.join(W, 'envs/room/spec.json'), 'w')); res['env_s'], _ = run(['node', os.path.join(E, 'env3d/render_env.js'), os.path.join(W, 'envs/room/spec.json'), os.path.join(W, 'envs/room')])
cs = {"characters": [{"id": "tester", "skin": "tan", "hair": {"style": "short"}, "garment": {"type": "suit", "color": "#1f3f7a", "shirt": "#f6f6f2", "tie": "#c43b4a"}, "headwear": {"type": "none"}, "states": [{"name": "idle", "pose": "rest", "expr": "neutral"}, {"name": "talk", "pose": "rest", "expr": "talk"}]}]}
json.dump(cs, open(os.path.join(W, 'cs.json'), 'w')); res['sprite_s'], _ = run(['node', os.path.join(E, 'characters/make_sprites.js'), os.path.join(W, 'cs.json'), os.path.join(W, 'characters')])
run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=220:duration=3', os.path.join(W, 'voiceover.wav')])
spec = {"format": "16x9", "fps": 30, "tail": 0.2, "shots": [
 {"type": "map", "t0": 0, "t1": 1.6, "plate": "st", "camera": [{"t": 0, "lonlat": [-59.8, -51.7], "view_km": 700, "rot": -.15, "pitch": .1}, {"t": .8, "lonlat": [-59.4, -51.7], "view_km": 460, "rot": .1, "pitch": .4}, {"t": 1.6, "lonlat": [-59.2, -51.7], "view_km": 330, "pitch": .35, "yaw": .1}],
  "spotlight": [{"t0": .2, "ramp": .8, "target": {"region": "Falkland"}}],
  "actors": [{"id": "sh", "kind": "vehicle", "asset": "warship", "length_km": 90, "keys": [{"t": 0, "lonlat": [-62.0, -52.8]}, {"t": 1.6, "lonlat": [-60.4, -52.2]}], "show": [0, 1.7], "label": "SHIP", "label_show": [.3, 1.6]},
             {"id": "w", "kind": "char", "char": "tester", "size_km": 40, "keys": [{"t": .3, "lonlat": [-59.3, -51.8]}, {"t": 1.2, "lonlat": [-58.9, -51.75]}], "show": [.3, 1.7]}],
  "fx": [{"type": "sweep", "region": "Falkland", "t0": .3, "t1": 1.6}, {"type": "explosion", "lonlat": [-60.2, -52.0], "t0": 1.0, "size_km": 40, "dur": 2}],
  "layers": [{"type": "date", "text": "1 JANUARY 2000", "t0": .2, "t1": 1.6}, {"type": "stat", "from": 0, "to": 99, "suffix": "%", "pos": [.5, .2], "t0": .4, "t1": 1.6, "label": "SELFTEST"}, {"type": "dots", "n": 40, "box": [.3, .7, .7, .8], "color": [222, 205, 176], "t0": .3, "t1": 1.2}]},
 {"type": "env", "t0": 1.6, "t1": 3.2, "env": "room", "view": "main", "camera": {"push": [1.0, 1.08]}, "characters": [{"id": "tester", "at": [0, 0.4], "enter": {"from": [-2.5, 0.8], "t0": 1.7, "t1": 2.5}, "script": [{"t": 2.6, "state": "talk"}]}], "layers": [{"type": "bubble", "icon": "chartdown", "pos": [.5, .3], "r": .09, "t0": 2.4, "t1": 3.1}]}], "transitions": [{"t": 1.6, "type": "whip"}], "sfx": [{"t": 1.0, "name": "boom", "gain": .5}, {"t": 1.6, "name": "whoosh", "gain": .4}]}
json.dump(spec, open(os.path.join(W, 'scenes.json'), 'w')); procs = str(os.cpu_count() or 2)
res['render_s'], out = run([sys.executable, '-m', 'geostory.build', os.path.join(W, 'scenes.json'), '--out', os.path.join(W, 'st.mp4'), '--procs', procs, '--crf', '30'], cwd=E)
n = len([f for f in os.listdir(os.path.join(W, 'frames')) if f.endswith('.jpg')]); res['sec_per_frame_wall'] = round(res['render_s'] / max(1, n), 2); res['frames'] = n; tj = {'workspace': W, 'format': '9x16', 't': .5, 'shot': {'type': 'map', 'plate': 'st', 'camera': [{'t': 0, 'lonlat': [-59.4, -51.7], 'view_km': 420, 'pitch': .4}], 'layers': []}, 'characters': [{'id': 'tester', 'state': 'talk', 'x': .5, 'h': .45}], 'text': {'words': ['SELF', 'TEST'], 'highlight': ['TEST'], 'pos': 'top'}}
json.dump(tj, open(os.path.join(W, 'thumb.json'), 'w')); res['thumb_s'], _ = run([sys.executable, os.path.join(E, 'tools/thumbnail.py'), os.path.join(W, 'thumb.json'), os.path.join(W, 'thumb.jpg')])
res['ok'] = os.path.exists(os.path.join(W, 'st.mp4')) and os.path.getsize(os.path.join(W, 'st.mp4')) > 5000 and os.path.exists(os.path.join(W, 'thumb.jpg'))
print(json.dumps(res, indent=1)); sys.exit(0 if res['ok'] else 1)
