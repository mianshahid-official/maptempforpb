import json, math, os, sys, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'geo')); from proj import PlateMeta
from scipy.ndimage import distance_transform_edt as edt
class G:
    """Geography helper for one plate: snap points to land/sea, random land points. G('falk') reads plates/falk.json + plates/falk_land.png from the CURRENT project folder."""
    def __init__(s, n, plates='plates'): s.m = PlateMeta(json.load(open(f'{plates}/{n}.json'))); s.l = cv2.imread(f'{plates}/{n}_land.png', 0) > 127; s.kpp = s.m.km_per_px(); s.din = edt(s.l) * s.kpp; s.dout = edt(~s.l) * s.kpp
    def _snap(s, cand, lon, lat):
        x, y = s.m.xy(lon, lat); x = int(np.clip(x, 0, s.l.shape[1] - 1)); y = int(np.clip(y, 0, s.l.shape[0] - 1))
        if cand[y, x]: return [lon, lat]
        _, (iy, ix) = edt(~cand, return_indices=True); return [round(v, 4) for v in s.m.lonlat(ix[y, x], iy[y, x])]
    def land(s, lon, lat, depth=0.0): return s._snap(s.l & (s.din >= depth), lon, lat)
    def sea(s, lon, lat, off=0.0): return s._snap((~s.l) & (s.dout >= off), lon, lat)
    def rand_land(s, bbox, n, seed, depth=2.0, mind=9.0):
        r = np.random.default_rng(seed); out = []; tries = 0
        while len(out) < n and tries < 4000:
            tries += 1; lon = r.uniform(bbox[0], bbox[2]); lat = r.uniform(bbox[1], bbox[3]); x, y = s.m.xy(lon, lat)
            if s.l[int(y), int(x)] and s.din[int(y), int(x)] >= depth and all(math.hypot((lon - o[0]) * 0.62, lat - o[1]) * 111 > mind for o in out): out.append([lon, lat])
        return out
IVORY = [246, 241, 232]; ICE = [196, 220, 236]; ROSE = [232, 198, 190]; CH = [222, 205, 176]
def cam(t, ll=None, km=500, rot=0, pitch=.4, yaw=0, follow=None, off=None, ease='spline'):
    k = {"t": t, "view_km": km, "rot": rot, "pitch": pitch, "yaw": yaw, "ease": ease}
    if follow: k['follow'] = follow; k['offset_km'] = off or [0, 0]
    else: k['lonlat'] = ll
    return k
def K(t, ll, **kw): d = {"t": t, "lonlat": ll}; d.update(kw); return d
def char(id, ch, size, keys, show=None, **kw): d = {"id": id, "kind": "char", "char": ch, "size_km": size, "keys": keys, "show": show or [keys[0]['t'] - .01, 1e9]}; d.update(kw); return d
def veh(id, asset, L, keys, show=None, **kw): d = {"id": id, "kind": "vehicle", "asset": asset, "length_km": L, "keys": keys, "show": show or [keys[0]['t'] - .01, 1e9]}; d.update(kw); return d
def prop(id, asset, size, ll, show, **kw): d = {"id": id, "kind": "prop", "asset": asset, "size_km": size, "keys": [K(show[0], ll)], "show": show}; d.update(kw); return d
def flag(id, design, size, ll, show, raise_=None): d = {"id": id, "kind": "flag", "design": design, "size_km": size, "keys": [K(show[0], ll)], "show": show}; d['raise'] = raise_ or [show[0], show[0] + .01]; return d

# --- shot-building conveniences -------------------------------------------------------------------------------------
class Story:
    """Collects shots + sfx cues. Usage: story = Story(); story.shots.append({...}); story.S(3.9, 'whoosh', .5); story.save('scenes.json', fmt='9x16')"""
    def __init__(self): self.shots = []; self.cues = []; self.transitions = []; self.grade = []
    def S(self, t, name, gain=.5): self.cues.append({"t": round(t, 2), "name": name, "gain": gain})
    def save(self, path='scenes.json', fmt='9x16', exposure=1.25, tail=1.0, voice='voiceover.wav', auto_transition_sfx=True, **extra):
        if auto_transition_sfx:
            for tr in self.transitions:
                if tr['type'] in ('whip', 'zoom'): self.S(tr['t'] - .05, 'whoosh', .35)
        spec = {"format": fmt, "exposure": exposure, "fps": 30, "tail": tail, "voice": voice, "shots": self.shots, "transitions": self.transitions, "grade": self.grade, "sfx": self.cues}; spec.update(extra)
        json.dump(spec, open(path, 'w'), indent=1); print('shots', len(self.shots), 'sfx', len(self.cues)); return spec
def date(t0, t1, text): return {"type": "date", "text": text, "t0": t0, "t1": t1}

# --- MANDATORY country / region highlight (docs/STYLE-BIBLE.md 3b) --------------------------------------------------------
PARTY = {"uk": [70, 125, 255], "scotland": [30, 190, 200], "ireland": [30, 215, 110], "iceland": [70, 225, 245], "denmark": [255, 100, 135], "claim": [255, 200, 70]}   # one vivid colour per party, reuse for flag / chip tint / area
def hl(name, t0, t1, color, fill_a=.62, line_s=1.0, fill_s=1.4, width=6):
    """Highlight the AREA of a country/region the moment it is spoken: outline draws along the border, colour floods outward, then stays tinted until t1.
    name = substring of a plate region name ('United Kingdom', 'Ireland', 'Iceland', 'Faeroe'); for sub-national areas pass polygon=[[lon,lat],...] via hlpoly()."""
    return {"type": "region", "name": name, "color": list(color), "t0": t0, "t1": t1, "line": [t0, t0 + line_s], "fill": [t0 + .3, t0 + .3 + fill_s], "fill_a": fill_a, "width": width}
def hlpoly(polygon, t0, t1, color, fill_a=.62, line_s=1.0, fill_s=1.4, width=6):
    d = hl('', t0, t1, color, fill_a, line_s, fill_s, width); d.pop('name'); d['polygon'] = polygon; return d
