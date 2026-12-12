"""proj.py - Web-Mercator helpers shared by plate builder and renderer."""
import math
R = 6378137.0
def merc(lon, lat):
    lat = max(-85.0, min(85.0, lat)); return (math.radians(lon) * R, math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * R)
def unmerc(x, y): return (math.degrees(x / R), math.degrees(2 * math.atan(math.exp(y / R)) - math.pi / 2))
class PlateMeta:
    """Plate pixel <-> lon/lat. Stored in <plate>.json next to <plate>.png"""
    def __init__(self, d): self.__dict__.update(d); self.x0, self.y1 = merc(self.bbox[0], self.bbox[1]); self.x1, self.y0 = merc(self.bbox[2], self.bbox[3])
    def xy(self, lon, lat):  # -> plate pixel (x right, y down) in STORED pixel units
        mx, my = merc(lon, lat); return ((mx - self.x0) / (self.x1 - self.x0) * self.width, (self.y0 - my) / (self.y0 - self.y1) * self.height)
    def lonlat(self, px, py):
        mx = self.x0 + px / self.width * (self.x1 - self.x0); my = self.y0 - py / self.height * (self.y0 - self.y1); return unmerc(mx, my)
    def km_per_px(self, lat=None):
        lat = lat if lat is not None else (self.bbox[1] + self.bbox[3]) / 2; return (self.x1 - self.x0) / self.width * math.cos(math.radians(lat)) / 1000.0
