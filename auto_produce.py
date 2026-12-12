#!/usr/bin/env python3
"""auto_produce.py - Turn input/script.txt (any length) into a sharp 1080p @ 30fps GeoStory MP4.
Automatically generates fast-paced neural TTS + word timings, detects countries/cities/years,
builds high-res map plates, composes animated 3D camera scenes, and renders with resume support.
"""
import asyncio, hashlib, json, math, os, re, subprocess, sys
import edge_tts

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(ROOT, 'config.json')
SCRIPT_PATH = os.path.join(ROOT, 'input', 'script.txt')
WORK = os.path.join(ROOT, 'workspace', 'auto')
OUT_DIR = os.path.join(ROOT, 'output')
OUT_MP4 = os.path.join(OUT_DIR, 'final_1080p_30fps.mp4')

PALETTE = [
    [235, 185, 65],   # gold
    [215, 68, 78],    # crimson
    [65, 130, 230],   # royal blue
    [55, 195, 145],   # teal
    [172, 112, 255],  # violet
    [240, 145, 58],   # amber
    [80, 210, 235],   # cyan
]

CITY_COORDS = {
    'berlin': [13.405, 52.52], 'munich': [11.582, 48.135], 'paris': [2.352, 48.856],
    'london': [-0.127, 51.507], 'warsaw': [21.012, 52.23], 'moscow': [37.617, 55.756],
    'vienna': [16.374, 48.208], 'rome': [12.496, 41.903], 'madrid': [-3.704, 40.417],
    'athens': [23.727, 37.984], 'istanbul': [28.978, 41.008], 'cairo': [31.236, 30.044],
    'beijing': [116.407, 39.904], 'tokyo': [139.692, 35.689], 'delhi': [77.209, 28.614],
    'mumbai': [72.878, 19.076], 'karachi': [67.001, 24.861], 'lahore': [74.359, 31.52],
    'islamabad': [73.048, 33.684], 'tehran': [51.389, 35.689], 'baghdad': [44.366, 33.315],
    'jerusalem': [35.214, 31.768], 'kyiv': [30.523, 50.45], 'stalingrad': [44.513, 48.708],
    'leningrad': [30.335, 59.934], 'prague': [14.438, 50.075], 'budapest': [19.04, 47.498],
    'amsterdam': [4.904, 52.368], 'brussels': [4.352, 50.85], 'lisbon': [-9.139, 38.722],
    'new york': [-74.006, 40.713], 'washington': [-77.037, 38.907], 'chicago': [-87.63, 41.878],
    'los angeles': [-118.244, 34.052], 'mexico city': [-99.133, 19.433], 'buenos aires': [-58.382, -34.604],
    'rio': [-43.173, -22.907], 'sydney': [151.209, -33.869], 'singapore': [103.82, 1.352],
    'seoul': [126.978, 37.567], 'bangkok': [100.502, 13.756], 'manila': [120.984, 14.599],
    'jakarta': [106.846, -6.209], 'kabul': [69.207, 34.555], 'danzig': [18.647, 54.352],
}

def load_cfg():
    defaults = {
        'voice': 'en-US-AndrewNeural', 'rate': '+16%', 'format': '16x9',
        'fps': 30, 'ssaa': 1.0, 'crf': 17, 'plate_tier': 'auto',
        'plate_width': 4096, 'biome': 'mixed', 'water': 'temperate', 'tail': 1.0
    }
    if os.path.exists(CFG_PATH):
        defaults.update(json.load(open(CFG_PATH, encoding='utf-8')))
    return defaults

async def synthesize(text, voice, rate, mp3_path, wav_path, words_path):
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary='WordBoundary')
    words = []
    with open(mp3_path, 'wb') as f:
        async for ch in comm.stream():
            if ch['type'] == 'audio':
                f.write(ch['data'])
            elif ch['type'] == 'WordBoundary':
                s = round(ch['offset'] / 10_000_000, 3)
                e = round((ch['offset'] + ch['duration']) / 10_000_000, 3)
                words.append({'word': ch['text'], 'start': s, 'end': e})
    json.dump(words, open(words_path, 'w', encoding='utf-8'), indent=1)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', mp3_path, '-ar', '48000', '-ac', '1', wav_path], check=True)
    dur = float(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1', wav_path
    ]).decode().strip())
    return dur, words

def load_country_centroids():
    p = os.path.join(ROOT, 'engine', 'geo', 'data', 'countries.geojson')
    gj = json.load(open(p, encoding='utf-8'))
    out = {}
    for feat in gj['features']:
        name = feat.get('properties', {}).get('name', '')
        if not name: continue
        geom = feat['geometry']
        polys = [geom['coordinates']] if geom['type'] == 'Polygon' else geom.get('coordinates', [])
        xs, ys = [], []
        for poly in polys:
            if not poly: continue
            for lon, lat in poly[0]:
                xs.append(lon); ys.append(lat)
        if xs:
            out[name] = {
                'center': [round(sum(xs)/len(xs), 3), round(sum(ys)/len(ys), 3)],
                'bbox': [min(xs), min(ys), max(xs), max(ys)],
            }
    return out

def split_sentences(text):
    parts = re.split(r'(?<=[.!?])\s+', text.strip())
    return [p.strip() for p in parts if p.strip()]

def map_sentences_to_times(sentences, words, total_dur):
    # Match sentence start/end proportionally via cumulative word counts (robust for TTS punctuation/dates)
    total_chars = sum(max(1, len(s)) for s in sentences)
    cur_t = 0.0
    spans = []
    wi = 0
    for idx, s in enumerate(sentences):
        s_words = re.findall(r"[A-Za-z0-9']+", s)
        start_t = words[wi]['start'] if wi < len(words) else cur_t
        est_end = start_t + (len(s) / total_chars) * total_dur
        adv = max(1, len(s_words))
        ni = min(len(words) - 1, wi + adv - 1) if words else 0
        if idx == len(sentences) - 1:
            end_t = total_dur
        else:
            # Look ahead slightly for matching pause
            end_t = words[ni]['end'] if wi < len(words) else est_end
            wi = min(len(words), ni + 1)
        end_t = max(start_t + 1.8, end_t)
        spans.append({'text': s, 't0': round(start_t, 2), 't1': round(end_t, 2)})
        cur_t = end_t
    # Ensure contiguous timeline
    spans[0]['t0'] = 0.0
    for i in range(len(spans) - 1):
        spans[i]['t1'] = max(spans[i]['t0'] + 1.5, spans[i + 1]['t0'])
    spans[-1]['t1'] = round(total_dur + 0.5, 2)
    return spans

def detect_entities(text, countries):
    tl = text.lower()
    found_c = []
    for cname in sorted(countries.keys(), key=len, reverse=True):
        if len(cname) >= 4 and re.search(r'\b' + re.escape(cname.lower()) + r'\b', tl):
            found_c.append(cname)
    found_cities = []
    for city, ll in CITY_COORDS.items():
        if re.search(r'\b' + re.escape(city) + r'\b', tl):
            found_cities.append((city.title(), ll))
    years = re.findall(r'\b(1[0-9]{3}|20[0-2][0-9])\b', text)
    return found_c, found_cities, years

def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    if not os.path.exists(SCRIPT_PATH):
        print('ERROR: Missing input/script.txt'); sys.exit(1)

    cfg = load_cfg()
    text = open(SCRIPT_PATH, encoding='utf-8').read().strip()
    if not text:
        print('ERROR: input/script.txt is empty'); sys.exit(1)

    sig = hashlib.sha256((text + json.dumps(cfg, sort_keys=True)).encode()).hexdigest()[:16]
    sig_path = os.path.join(WORK, '.sig')
    mp3_path = os.path.join(WORK, 'voiceover.mp3')
    wav_path = os.path.join(WORK, 'voiceover.wav')
    words_path = os.path.join(WORK, 'words.json')
    scenes_path = os.path.join(WORK, 'scenes.json')
    plates_dir = os.path.join(WORK, 'plates')

    reuse = os.path.exists(sig_path) and open(sig_path).read().strip() == sig and os.path.exists(scenes_path) and os.path.exists(wav_path)

    if reuse:
        print('Script & config unchanged - resuming existing render...')
    else:
        print(f'[1/3] Generating fast-paced voiceover ({cfg["voice"]} @ {cfg["rate"]})...')
        dur, words = asyncio.run(synthesize(text, cfg['voice'], cfg['rate'], mp3_path, wav_path, words_path))
        print(f'      Voiceover ready: {dur:.1f}s ({len(words)} timed word tokens)')

        countries = load_country_centroids()
        sentences = split_sentences(text)
        spans = map_sentences_to_times(sentences, words, dur)

        # Gather all mentioned countries/cities to pick an optimal plate bbox
        all_c, all_cities = [], []
        for sp in spans:
            fc, fci, _ = detect_entities(sp['text'], countries)
            all_c.extend(fc); all_cities.extend(fci)

        uniq_c = list(dict.fromkeys(all_c))
        if uniq_c or all_cities:
            lons, lats = [], []
            for cn in uniq_c[:12]:
                bb = countries[cn]['bbox']
                # Skip huge Russia/Antarctica spanning across antimeridian from dominating bbox
                if bb[2] - bb[0] < 120:
                    lons += [bb[0], bb[2]]; lats += [bb[1], bb[3]]
            for _, ll in all_cities[:12]:
                lons.append(ll[0]); lats.append(ll[1])
            if lons:
                lon0, lon1 = max(-175, min(lons) - 10), min(175, max(lons) + 10)
                lat0, lat1 = max(-55, min(lats) - 7), min(72, max(lats) + 7)
            else:
                lon0, lat0, lon1, lat1 = -15, 35, 35, 62
        else:
            lon0, lat0, lon1, lat1 = -15, 35, 35, 62

        # Ensure generous aspect coverage for 16:9 swoops
        if (lon1 - lon0) < 24:
            mid = (lon0 + lon1) / 2; lon0, lon1 = max(-175, mid - 12), min(175, mid + 12)
        if (lat1 - lat0) < 14:
            mid = (lat0 + lat1) / 2; lat0, lat1 = max(-55, mid - 7), min(72, mid + 7)

        print(f'[2/3] Building sharp map plate ({cfg["plate_width"]}px, tier={cfg["plate_tier"]}, bbox={lon0:.1f},{lat0:.1f},{lon1:.1f},{lat1:.1f})...')
        os.makedirs(plates_dir, exist_ok=True)
        cmd_plate = [
            sys.executable, os.path.join(ROOT, 'engine', 'geo', 'build_plate.py'),
            '--name', 'main', '--bbox', str(round(lon0, 2)), str(round(lat0, 2)), str(round(lon1, 2)), str(round(lat1, 2)),
            '--biome', cfg['biome'], '--water', cfg['water'], '--relief', '1.0',
            '--width', str(cfg['plate_width']), '--tier', cfg['plate_tier'],
            '--ocean_smooth', '35', '--deep_flat_m', '200', '--out', plates_dir
        ]
        subprocess.run(cmd_plate, check=True)

        # Build scenes.json dynamically
        color_map = {c: PALETTE[i % len(PALETTE)] for i, c in enumerate(uniq_c)}
        default_center = [round((lon0 + lon1) / 2, 2), round((lat0 + lat1) / 2, 2)]
        wide_km = max(900, min(6500, (lon1 - lon0) * 62))
        shots, sfx = [], []
        active_c = uniq_c[0] if uniq_c else None
        last_center = default_center

        # Group short sentences (<3.5s) gently with next so shots stay cinematic (4-10s)
        grouped = []
        for sp in spans:
            if grouped and (grouped[-1]['t1'] - grouped[-1]['t0']) < 4.5:
                grouped[-1]['text'] += ' ' + sp['text']
                grouped[-1]['t1'] = sp['t1']
            else:
                grouped.append(dict(sp))

        for idx, g in enumerate(grouped):
            t0, t1 = g['t0'], g['t1']
            fc, fci, years = detect_entities(g['text'], countries)
            if fc: active_c = fc[0]
            if fci:
                target_ll = fci[0][1]
                km = max(wide_km * 0.42, 480)
            elif active_c:
                target_ll = countries[active_c]['center']
                bb = countries[active_c]['bbox']
                span_km = max((bb[2] - bb[0]) * 75, (bb[3] - bb[1]) * 111)
                km = max(wide_km * 0.35, min(wide_km * 0.85, span_km * 1.45))
            else:
                target_ll = default_center
                km = wide_km * 0.72

            rot0 = -0.14 if idx % 2 == 0 else 0.14
            rot1 = 0.10 if idx % 2 == 0 else -0.10
            layers, fx = [], []

            if years:
                layers.append({'type': 'date', 'text': years[0], 't0': round(t0 + 0.15, 2), 't1': round(t1 - 0.15, 2)})

            if fc:
                for cn in fc[:3]:
                    layers.append({
                        'type': 'zonefill', 'regions': [cn], 'color': color_map.get(cn, PALETTE[0]),
                        't0': round(t0 + 0.1, 2), 't1': t1, 'fill_a': 0.48, 'out_s': 0.8
                    })
                lbl_c = fc[0]
                layers.append({
                    'type': 'label', 'lonlat': countries[lbl_c]['center'], 'text': lbl_c.upper(),
                    't0': round(t0 + 0.4, 2), 't1': round(t1 - 0.2, 2), 'size': 34
                })
                fx.append({
                    'type': 'ripple', 'lonlat': countries[lbl_c]['center'], 't0': round(t0 + 0.25, 2),
                    'dur': 1.5, 'radius_km': round(km * 0.16, 1), 'rings': 2, 'color': color_map.get(lbl_c, PALETTE[0])
                })
            elif fci:
                cname, cll = fci[0]
                layers.append({'type': 'marker', 'lonlat': cll, 't0': round(t0 + 0.2, 2), 't1': t1, 'color': PALETTE[0]})
                layers.append({'type': 'label', 'lonlat': cll, 'text': cname.upper(), 't0': round(t0 + 0.35, 2), 't1': round(t1 - 0.2, 2), 'size': 34, 'dy': 90})
                fx.append({'type': 'ripple', 'lonlat': cll, 't0': round(t0 + 0.25, 2), 'dur': 1.4, 'radius_km': round(km * 0.14, 1), 'rings': 2, 'color': PALETTE[0]})
            elif active_c:
                layers.append({
                    'type': 'zonefill', 'regions': [active_c], 'color': color_map.get(active_c, PALETTE[0]),
                    't0': t0, 't1': t1, 'fill_a': 0.38, 'sweep': False, 'out_s': 0.1
                })

            shots.append({
                'type': 'map', 't0': t0, 't1': t1, 'plate': 'main', 'sat': 0.82,
                'camera': [
                    {'t': t0, 'lonlat': last_center, 'view_km': round(km * 1.15, 1), 'rot': rot0, 'pitch': 0.48, 'yaw': 0.05, 'ease': 'spline'},
                    {'t': round((t0 + t1) / 2, 2), 'lonlat': target_ll, 'view_km': round(km, 1), 'rot': 0.0, 'pitch': 0.45, 'yaw': -0.03, 'ease': 'spline'},
                    {'t': t1, 'lonlat': target_ll, 'view_km': round(km * 0.92, 1), 'rot': rot1, 'pitch': 0.44, 'yaw': 0.04, 'ease': 'spline'},
                ],
                'layers': layers, 'fx': fx
            })
            sfx.append({'t': round(t0, 2), 'name': 'whoosh' if idx > 0 else 'whoosh_big', 'gain': 0.35})
            if fc or fci:
                sfx.append({'t': round(t0 + 0.25, 2), 'name': 'pop', 'gain': 0.28})
            last_center = target_ll

        spec = {
            'format': cfg['format'], 'fps': cfg['fps'], 'ssaa': cfg['ssaa'],
            'exposure': 1.25, 'tail': cfg['tail'], 'voice': 'voiceover.wav',
            'shots': shots, 'transitions': [], 'grade': [], 'sfx': sfx
        }
        json.dump(spec, open(scenes_path, 'w', encoding='utf-8'), indent=1)
        open(sig_path, 'w').write(sig)
        # Clear old frames if script changed
        old_frames = os.path.join(WORK, 'frames')
        if os.path.isdir(old_frames):
            for fn in os.listdir(old_frames):
                if fn.endswith('.jpg'):
                    try: os.remove(os.path.join(old_frames, fn))
                    except OSError: pass
        print(f'      Built scenes.json ({len(shots)} shots, {len(uniq_c)} countries detected)')

    print(f'[3/3] Rendering Full HD 1080p @ {cfg["fps"]}fps (CRF {cfg["crf"]}, ssaa {cfg["ssaa"]})...')
    env = dict(os.environ)
    env['PYTHONPATH'] = os.path.join(ROOT, 'engine')
    cmd_render = [
        sys.executable, '-m', 'geostory.build', scenes_path,
        '--voice', wav_path, '--out', OUT_MP4,
        '--ssaa', str(cfg['ssaa']), '--crf', str(cfg['crf'])
    ]
    subprocess.run(cmd_render, cwd=os.path.join(ROOT, 'engine'), env=env, check=True)
    print(f'\nCOMPLETE: {OUT_MP4}')

if __name__ == '__main__':
    main()
