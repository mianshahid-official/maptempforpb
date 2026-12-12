#!/usr/bin/env python3
"""find_region.py <text> [--pad 1.15] [--largest]  -> matching Natural-Earth names + a bbox you can paste into build_plate.py --bbox.
   Use the printed NAME in scenes.json region layers ("name": ...) and spotlight targets ("region": ...)."""
import sys, os, json, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('text', nargs='+'); ap.add_argument('--pad', type=float, default=1.15); ap.add_argument('--largest', action='store_true', help='ignore far-flung overseas pieces'); a = ap.parse_args()
p = os.path.join(HERE, 'data', 'countries.geojson')
if not os.path.exists(p): os.system(f'node "{os.path.join(HERE, "make_geojson.js")}"')
g = json.load(open(p)); lo = [999, 999, -999, -999]; hits = []
for f in g['features']:
    n = f['properties'].get('name') or ''
    if not any(t.lower() in n.lower() for t in a.text): continue
    polys = f['geometry']['coordinates'] if f['geometry']['type'] == 'MultiPolygon' else [f['geometry']['coordinates']]
    if a.largest: polys = [max(polys, key=lambda pl: len(pl[0]))]
    for pl in polys:
        for x, y in pl[0]: lo = [min(lo[0], x), min(lo[1], y), max(lo[2], x), max(lo[3], y)]
    hits.append(n)
if not hits: print('no match. Try a shorter text (e.g. "Falkland", "Indones", "Korea").'); sys.exit(1)
cx, cy = (lo[0] + lo[2]) / 2, (lo[1] + lo[3]) / 2; w, h = (lo[2] - lo[0]) * a.pad, (lo[3] - lo[1]) * a.pad
print('matches:', hits); print(f'bbox (tight): {lo[0]:.2f} {lo[1]:.2f} {lo[2]:.2f} {lo[3]:.2f}'); print(f'bbox (padded x{a.pad}): {cx - w / 2:.2f} {cy - h / 2:.2f} {cx + w / 2:.2f} {cy + h / 2:.2f}   centre lon/lat: {cx:.2f} {cy:.2f}')
print('REMINDER: the plate bbox must be MUCH larger than the largest camera view (rotation + pitch reveal extra area): use >= 2.2x the widest view.')
