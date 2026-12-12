#!/usr/bin/env python3
"""build_plate.py - satellite-style map plate for ANY real place (real coastlines + borders, real relief when reachable).

  python3 build_plate.py --name falklands --bbox -62.3 -52.6 -57.4 -50.8 --biome tundra --water cold --out workspace/plates
Tiers (auto): imagery(NASA GIBS BlueMarble) -> terrain(AWS Terrarium DEM) -> vector(procedural relief inside the REAL coastline).
Always writes: <name>.png  <name>.json (meta)  <name>_regions.json (country polygons in lon/lat)  <name>_borders.json
"""
import os, sys, json, math, argparse, io, urllib.request
import numpy as np, cv2
from scipy.ndimage import gaussian_filter, zoom as ndzoom
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from proj import merc, unmerc, PlateMeta

BIOMES = {  # vegetation ramp by 'greenness' 0..1
 'temperate': [(0, (178, 164, 108)), (.35, (140, 146, 84)), (.7, (96, 124, 66)), (1, (60, 92, 52))],
 'tundra': [(0, (150, 136, 100)), (.4, (128, 130, 88)), (.75, (104, 116, 80)), (1, (84, 100, 72))],
 'tropical': [(0, (150, 168, 92)), (.4, (84, 134, 60)), (.75, (48, 104, 48)), (1, (30, 78, 40))],
 'desert': [(0, (214, 182, 124)), (.4, (200, 160, 100)), (.75, (176, 134, 84)), (1, (150, 116, 76))],
 'boreal': [(0, (120, 130, 88)), (.4, (70, 100, 64)), (.75, (44, 78, 54)), (1, (30, 60, 46))],
 'arctic': [(0, (226, 232, 236)), (.4, (200, 208, 214)), (.75, (150, 156, 160)), (1, (120, 126, 128))],
 'mixed': [(0, (190, 166, 108)), (.35, (140, 146, 84)), (.7, (84, 120, 62)), (1, (46, 84, 46))],
}
WATERS = {
 'tropical': [(0, (120, 215, 196)), (.05, (70, 182, 178)), (.2, (36, 132, 164)), (.5, (20, 90, 140)), (1, (10, 56, 100))],
 'temperate': [(0, (112, 182, 170)), (.06, (62, 146, 156)), (.22, (34, 108, 144)), (.55, (20, 76, 120)), (1, (10, 50, 92))],
 'cold': [(0, (110, 168, 178)), (.06, (64, 126, 154)), (.22, (38, 94, 138)), (.55, (24, 66, 110)), (1, (12, 44, 84))],
}
def ramp(t, stops):
    pos = [s[0] for s in stops]; t = np.clip(t, pos[0], pos[-1]); return np.dstack([np.interp(t, pos, [s[1][c] for s in stops]) for c in range(3)]).astype(np.float32)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def fbm(rng, h, w, base, octs=6, gain=.52):
    acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0.0; f = base
    for _ in range(octs):
        gh, gw = max(3, int(f * h / max(h, w))) + 3, max(3, int(f * w / max(h, w))) + 3
        g = rng.standard_normal((gh, gw)).astype(np.float32); z = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); acc += amp * z; tot += amp; amp *= gain; f *= 2
    acc /= tot; return (acc - acc.min()) / (acc.max() - acc.min() + 1e-9)
def hillshade(z_m, m_per_px, exag=2.0, az=(-.6, -.6, .55)):
    gy, gx = np.gradient(z_m / m_per_px); gx *= exag; gy *= exag; n = np.dstack([-gx, -gy, np.ones_like(z_m)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array(az, np.float32); L /= np.linalg.norm(L); s = n @ L; return np.clip(1 + (s - L[2]) * 1.7, .45, 1.55)

def load_geo():
    d = os.path.join(HERE, 'data')
    if not os.path.exists(os.path.join(d, 'land.geojson')): os.system(f'node "{os.path.join(HERE, "make_geojson.js")}"')
    return [json.load(open(os.path.join(d, f))) for f in ('land.geojson', 'countries.geojson', 'borders.geojson')]
def polys_of(geom):
    if geom['type'] == 'Polygon': return [geom['coordinates']]
    if geom['type'] == 'MultiPolygon': return geom['coordinates']
    return []
def _clip_ring(ring, x0, y0, x1, y1):
    """Sutherland-Hodgman clip of a lon/lat ring to a rectangle (keeps cv2.fillPoly inside its fixed-point range)."""
    pts = [tuple(p) for p in ring]
    def clip(pts, inside, inter):
        out = []
        for k in range(len(pts)):
            a, b = pts[k - 1], pts[k]
            if inside(b):
                if not inside(a): out.append(inter(a, b))
                out.append(b)
            elif inside(a): out.append(inter(a, b))
        return out
    def ix(xc): return lambda a, b: (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / ((b[0] - a[0]) or 1e-12))
    def iy(yc): return lambda a, b: (a[0] + (b[0] - a[0]) * (yc - a[1]) / ((b[1] - a[1]) or 1e-12), yc)
    for ins, it in ((lambda p: p[0] >= x0, ix(x0)), (lambda p: p[0] <= x1, ix(x1)), (lambda p: p[1] >= y0, iy(y0)), (lambda p: p[1] <= y1, iy(y1))):
        if not pts: break
        pts = clip(pts, ins, it)
    return pts
def _unwrap(ring):
    """Rings cut at the antimeridian (Afro-Eurasia, Russia, Antarctica...) have seam points at x=-180/+180 that make one edge span the whole world
    (it paints a world-wide strip). Snap seam points to the side the ring body lives on; fall back to cumulative unwrapping."""
    a = np.array(ring, np.float64)
    if len(a) < 3 or np.abs(np.diff(a[:, 0])).max() < 180: return ring
    seam = np.abs(np.abs(a[:, 0]) - 180) < 1e-6; body = a[~seam, 0]
    if len(body) and body.max() > 90 and body.min() > -90: a[seam, 0] = 180.0
    elif len(body) and body.min() < -90 and body.max() < 90: a[seam, 0] = -180.0
    if np.abs(np.diff(a[:, 0])).max() >= 180:
        d = np.diff(a[:, 0]); a[:, 0] += np.concatenate([[0], np.cumsum(-360 * np.sign(d) * (np.abs(d) > 180))])
        m = a[:, 0].mean(); a[:, 0] += -360 * round(m / 360)
    return a.tolist()
def rasterize(polys, meta, scale=1.0):
    W, H = int(meta.width * scale), int(meta.height * scale); m = np.zeros((H, W), np.uint8); bb = meta.bbox; padx = (bb[2] - bb[0]) * .05 + .2; pady = (bb[3] - bb[1]) * .05 + .2
    box = (bb[0] - padx, max(-84.9, bb[1] - pady), bb[2] + padx, min(84.9, bb[3] + pady))
    for poly in polys:
        r0 = np.array(poly[0], np.float64)
        if r0[:, 0].max() < box[0] or r0[:, 0].min() > box[2] or r0[:, 1].max() < box[1] or r0[:, 1].min() > box[3]: continue
        for k, ring in enumerate(poly):
            ring = _unwrap(ring)
            cl = _clip_ring(ring, *box)
            if len(cl) < 3: continue
            pts = np.array([meta.xy(x, y) for x, y in cl]) * scale; cv2.fillPoly(m, [np.round(pts * 16).astype(np.int32)], 255 if k == 0 else 0, cv2.LINE_AA, shift=4)
    return m
def tile_xy(lon, lat, z): n = 2 ** z; return (lon + 180) / 360 * n, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
MAX_TILES = 220
def fetch_tiles(url_fmt, bbox, W, H, ext, zmax):
    z = int(min(zmax, max(2, math.ceil(math.log2(W / max(bbox[2] - bbox[0], 1e-6) * 360 / 256)))))
    x0f, y0f = tile_xy(bbox[0], bbox[3], z); x1f, y1f = tile_xy(bbox[2], bbox[1], z); xs, ys = range(int(x0f), int(x1f) + 1), range(int(y0f), int(y1f) + 1)
    if len(xs) * len(ys) > MAX_TILES: z -= 1; return fetch_tiles(url_fmt, bbox, W, H, ext, z) if z > 2 else None
    big = np.zeros((len(ys) * 256, len(xs) * 256, 3), np.uint8)
    for j, ty in enumerate(ys):
        for i, tx in enumerate(xs):
            u = url_fmt.format(z=z, x=tx, y=ty); req = urllib.request.Request(u, headers={'User-Agent': 'GeoStoryPack/1.0'})
            data = urllib.request.urlopen(req, timeout=20).read(); im = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            if im is None: return None
            big[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = cv2.resize(im, (256, 256))
    cx0, cy0 = (x0f - xs[0]) * 256, (y0f - ys[0]) * 256; cx1, cy1 = (x1f - xs[0]) * 256, (y1f - ys[0]) * 256
    crop = big[int(cy0):int(math.ceil(cy1)), int(cx0):int(math.ceil(cx1))]; return cv2.resize(crop, (W, H), interpolation=cv2.INTER_CUBIC)
def try_dem(bbox, W, H):
    try:
        im = fetch_tiles('https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png', bbox, W, H, 'png', 10)
        if im is None: return None
        b, g, r = [im[..., i].astype(np.float32) for i in range(3)]; return (r * 256 + g + b / 256) - 32768  # cv2 gives BGR
    except Exception as e: print('  [terrain tier unavailable]', type(e).__name__); return None
def try_imagery(bbox, W, H):
    try:
        im = fetch_tiles('https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg', bbox, W, H, 'jpeg', 8)
        return None if im is None else im[:, :, ::-1].astype(np.float32)
    except Exception as e: print('  [imagery tier unavailable]', type(e).__name__); return None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--name', required=True); ap.add_argument('--bbox', nargs=4, type=float, required=True, metavar=('LON0', 'LAT0', 'LON1', 'LAT1'))
    ap.add_argument('--width', type=int, default=4096, help='long side in px'); ap.add_argument('--biome', default='mixed', choices=BIOMES); ap.add_argument('--water', default='temperate', choices=WATERS)
    ap.add_argument('--relief', type=float, default=1.0, help='0 flat .. 2 mountainous (vector tier)'); ap.add_argument('--shelf_km', type=float, default=60); ap.add_argument('--tier', default='auto', choices=['auto', 'vector', 'terrain', 'imagery'])
    ap.add_argument('--seed', type=int, default=7); ap.add_argument('--max_tiles', type=int, default=220, help='DEM tile budget (raise for huge plates)'); ap.add_argument('--ocean_smooth', type=float, default=9, help='blur (px) of the sea-colour depth: raise to remove seamount blotches'); ap.add_argument('--deep_flat_m', type=float, default=0, help='if >0, depths below this are flattened to one tone (clean open ocean)'); ap.add_argument('--out', default='.'); a = ap.parse_args(); globals()['MAX_TILES'] = a.max_tiles
    os.makedirs(a.out, exist_ok=True); bb = a.bbox; x0, y1 = merc(bb[0], bb[1]); x1, y0 = merc(bb[2], bb[3]); ar = (x1 - x0) / (y0 - y1)
    W, H = (a.width, int(round(a.width / ar))) if ar >= 1 else (int(round(a.width * ar)), a.width)
    meta = PlateMeta({'name': a.name, 'bbox': bb, 'width': W, 'height': H, 'proj': 'mercator'}); rng = np.random.default_rng(a.seed)
    land_gj, ctry_gj, border_gj = load_geo(); polys = [p for f in land_gj['features'] for p in polys_of(f['geometry'])]
    land = rasterize(polys, meta); land = cv2.GaussianBlur(land, (0, 0), .8).astype(np.float32) / 255.; L = land > .5
    km_px = meta.km_per_px(); m_px = km_px * 1000.0; print(f'plate {W}x{H}px  {km_px:.3f} km/px')
    dem = None; imagery = None
    if a.tier in ('auto', 'imagery'): imagery = try_imagery(bb, W, H)
    if a.tier in ('auto', 'terrain', 'imagery') and (imagery is None or a.tier == 'auto'): dem = try_dem(bb, W, H)
    tier = 'imagery' if imagery is not None else ('terrain' if dem is not None else 'vector'); print('tier:', tier)
    din = cv2.distanceTransform(L.astype(np.uint8), cv2.DIST_L2, 5) * km_px; dout = cv2.distanceTransform((~L).astype(np.uint8), cv2.DIST_L2, 5) * km_px
    n1 = fbm(rng, H, W, 6); n2 = fbm(rng, H, W, 22, 5); ridge = 1 - np.abs(2 * fbm(rng, H, W, 10, 5) - 1)
    if dem is not None: z = np.where(L, np.maximum(dem, 1), dem)
    else:
        inland = smooth(0, 40 * max(.3, 1.0), din)  # relief grows away from the coast
        z = np.where(L, (50 + (n1 * .5 + ridge * (.4 + n2) * 1.1) * 1000 * a.relief * (.2 + .8 * inland)), -(40 + 4200 * smooth(0, a.shelf_km * 3.5, dout) ** .8 + 250 * (n2 - .5) + (ridge - .5) * 400 * smooth(a.shelf_km, a.shelf_km * 3, dout)))
        z = np.where(~L, np.minimum(z, -8 - 60 * smooth(0, a.shelf_km, dout)), z)
    zs = gaussian_filter(z.astype(np.float32), 1.2); hs = hillshade(zs, m_px, 5.0 if tier == 'vector' else 2.0)
    # ----- colours
    depth_t = np.clip((-np.minimum(z, 0)) / 4500.0, 0, 1); shelf_t = np.clip(depth_t, 0, 1)
    water_t = np.clip((gaussian_filter(np.minimum(np.maximum(-z, 0), a.deep_flat_m) if a.deep_flat_m > 0 else np.maximum(-z, 0), a.ocean_smooth) / 900.0) ** .55 * 1.0 + (n1 - .5) * .04, 0, 1)
    ocean = ramp(water_t, WATERS[a.water])
    elev_t = np.clip(np.maximum(z, 0) / (1400 * max(a.relief, .3)), 0, 1)
    green = np.clip(.15 + .75 * fbm(rng, H, W, 7, 6) - .55 * elev_t + .1 * n2, 0, 1)
    patch = fbm(rng, H, W, 34, 5); col = ramp(np.clip(green + (patch - .5) * .5, 0, 1), BIOMES[a.biome]) * (.8 + .4 * fbm(rng, H, W, 150, 4, .6))[..., None]; col = col * (1 - .18 * smooth(.2, .0, din / 6.0 + .0)[..., None] * 0)
    rock = np.array([118, 108, 96], np.float32); rk = smooth(.35, .8, elev_t + (n2 - .5) * .3); col = col * (1 - rk)[..., None] + rock * rk[..., None]
    if a.biome in ('arctic', 'boreal'): sn = smooth(.55, .95, elev_t + (n1 - .5) * .3) * (1 if a.biome == 'arctic' else .6); col = col * (1 - sn[..., None]) + np.array([244, 246, 249]) * sn[..., None]
    beach = (1 - smooth(0, .6 / max(km_px, .02) * .004 + .25, din)) * L * .55; col = col * (1 - beach[..., None]) + np.array([222, 210, 176]) * beach[..., None]
    if imagery is not None: base = imagery; img = np.where(L[..., None], base * (.9 + .1 * hs[..., None]), base)
    else: img = np.where(L[..., None], col, ocean); hs_o = hillshade(gaussian_filter(zs, 5), m_px, 1.5); img = img * (np.where(L, hs, hs_o ** .5)[..., None])
    land_f = gaussian_filter(land, 1.0); edge = np.clip(1 - np.abs(land_f - .5) * 3.0, 0, 1)
    foam = edge * (1 - land_f) * .4; img = img + foam[..., None] * np.array([190, 225, 220])
    # slight grade + vignette
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((xx - W / 2) / (W * .8), (yy - H / 2) / (H * .8)); img = img * (1 - .22 * np.clip(r - .45, 0, 1)[..., None]); img = np.clip((img - 128) * 1.05 + 128, 0, 255)
    deep = np.array(WATERS[a.water][-1][1], np.float32); ew = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy]) / (0.07 * min(W, H)); ew = smooth(0, 1, np.clip(ew, 0, 1)); img = (img * ew[..., None] + deep * (1 - ew[..., None])).astype(np.uint8)
    cv2.imwrite(os.path.join(a.out, a.name + '.png'), cv2.cvtColor(img, cv2.COLOR_RGB2BGR)); cv2.imwrite(os.path.join(a.out, a.name + '_land.png'), (L * 255).astype(np.uint8))
    meta_d = {k: getattr(meta, k) for k in ('name', 'bbox', 'width', 'height', 'proj')}; meta_d.update(tier=tier, km_px=km_px, deep=[float(v) for v in deep], biome=a.biome, water=a.water); json.dump(meta_d, open(os.path.join(a.out, a.name + '.json'), 'w'))
    regs = []
    for f in ctry_gj['features']:
        ps = polys_of(f['geometry']); keep = []
        for p in ps:
            r0 = np.array(p[0]);
            if r0[:, 0].max() < bb[0] or r0[:, 0].min() > bb[2] or r0[:, 1].max() < bb[1] or r0[:, 1].min() > bb[3]: continue
            keep.append(p)
        if keep: regs.append({'name': f['properties'].get('name'), 'id': f.get('id'), 'polygons': keep})
    json.dump(regs, open(os.path.join(a.out, a.name + '_regions.json'), 'w'))
    lines = []
    for g in ([border_gj['geometry']] if 'geometry' in border_gj else [border_gj]):
        for ls in (g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]):
            ls = np.array(ls);
            if ls[:, 0].max() < bb[0] or ls[:, 0].min() > bb[2] or ls[:, 1].max() < bb[1] or ls[:, 1].min() > bb[3]: continue
            lines.append(ls.tolist())
    json.dump(lines, open(os.path.join(a.out, a.name + '_borders.json'), 'w')); print('regions:', [r['name'] for r in regs][:12], '| border lines:', len(lines)); print('done', os.path.join(a.out, a.name + '.png'))
if __name__ == '__main__': main()
