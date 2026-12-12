#!/usr/bin/env python3
"""setup.py - one-command installer + self-test for the GeoStory Studio Pack.  python3 setup/setup.py  (or bash setup/setup.sh)
Everything heavy runs on THIS machine/cloud box; the viewer/user only needs a browser to look at results."""
import os, sys, shutil, subprocess, platform, json, time, urllib.request
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); SETUP = os.path.join(ROOT, 'setup'); IS_WIN = platform.system() == 'Windows'
def sh(cmd, check=False, **kw):
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, **kw)
    if check and r.returncode: raise RuntimeError(f'{cmd}\n{r.stdout[-800:]}\n{r.stderr[-800:]}')
    return r
def have(c): return shutil.which(c) is not None
def step(m): print(f'\n== {m}', flush=True)
rep = ['# ENV REPORT', time.strftime('%Y-%m-%d %H:%M:%S'), f'- OS: {platform.platform()}', f'- CPU cores: {os.cpu_count()}', f'- Python: {sys.version.split()[0]}']
try:
    import resource; mem = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2 ** 30; rep.append(f'- RAM: {mem:.1f} GB')
except Exception: pass
rep.append(f'- GPU: {"NVIDIA" if have("nvidia-smi") else "none (CPU rendering - fine)"}')
# ---- system packages
step('System tools (ffmpeg, node >= 18, python3)')
def pm_install(pkgs):
    sys_ = platform.system()
    if sys_ == 'Linux' and have('apt-get'): pre = '' if (hasattr(os, 'geteuid') and os.geteuid() == 0) else 'sudo '; return sh(f'{pre}apt-get update -y && {pre}apt-get install -y {" ".join(pkgs)}')
    if sys_ == 'Darwin' and have('brew'): return sh('brew install ' + ' '.join(pkgs))
    if IS_WIN and have('winget'): return sh('winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements & winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements')
    return None
missing = [p for p, c in (('ffmpeg', 'ffmpeg'), ('nodejs', 'node'), ('npm', 'npm')) if not have(c)]
if missing: print('missing:', missing, '-> trying package manager'); pm_install(missing + (['python3-pip'] if not have('pip3') and platform.system() == 'Linux' else []))
for c in ('ffmpeg', 'node', 'npm'):
    if not have(c): print(f'!! {c} still missing. Install it manually (Windows users: use WSL2 Ubuntu), then re-run setup.'); rep.append(f'- {c}: MISSING'); open(os.path.join(ROOT, 'ENV-REPORT.md'), 'w').write('\n'.join(rep)); sys.exit(2)
    rep.append(f'- {c}: ' + sh([shutil.which(c) or c, '-version' if c == 'ffmpeg' else '--version']).stdout.splitlines()[0][:60])
nv = int(sh('node --version').stdout.strip().lstrip('v').split('.')[0]); assert nv >= 18, f'node {nv} too old (need >= 18)'
# ---- python libs
step('Python libraries')
req = os.path.join(SETUP, 'requirements.txt'); r = sh([sys.executable, '-m', 'pip', 'install', '-q', '-r', req])
if r.returncode: r = sh([sys.executable, '-m', 'pip', 'install', '-q', '--break-system-packages', '-r', req])
if r.returncode:  # pocketsphinx is optional (forced alignment); retry without it
    lines = [l for l in open(req).read().splitlines() if 'pocketsphinx' not in l]; open(req + '.tmp', 'w').write('\n'.join(lines)); r = sh([sys.executable, '-m', 'pip', 'install', '-q', '--break-system-packages', '-r', req + '.tmp']); rep.append('- pocketsphinx: NOT installed (fallback word timing will be used)')
assert r.returncode == 0, r.stderr[-800:]
for m in ('numpy', 'scipy', 'cv2', 'PIL', 'soundfile'): __import__(m)
try: import pocketsphinx; rep.append('- pocketsphinx: ok (forced alignment)')
except Exception: rep.append('- pocketsphinx: missing (fallback timing)')
# ---- node libs
step('Node libraries (three.js, playwright, world-atlas)')
r = sh('npm install --no-audit --no-fund', cwd=SETUP); assert r.returncode == 0, r.stderr[-800:]
# ---- chromium (for 3D environments + character sprites)
step('Chromium (headless, WebGL via software rendering)')
chrome = os.environ.get('CHROME_PATH')
cands = [chrome] + [os.path.join(b, d, x) for b in ('/opt/pw-browsers',) if os.path.isdir(b) for d in sorted(os.listdir(b)) if d.startswith('chromium-') for x in ('chrome-linux64/chrome', 'chrome-linux/chrome')]
cands += [shutil.which(c) for c in ('chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable')]
found = next((c for c in cands if c and os.path.exists(c)), None)
if not found:
    r = sh('npx playwright install chromium', cwd=SETUP); print(r.stdout[-300:], r.stderr[-300:])
    if platform.system() == 'Linux': sh('npx playwright install-deps chromium', cwd=SETUP)
else: os.environ['CHROME_PATH'] = found
rep.append(f'- Chromium: {found or "playwright-managed"}')
# ---- geodata
step('Geography data (Natural Earth via npm world-atlas)')
r = sh(['node', os.path.join(ROOT, 'engine/geo/make_geojson.js')]); assert r.returncode == 0, r.stderr[-500:]
# ---- network capabilities -> map tier
step('Network capabilities')
def reach(u):
    try: urllib.request.urlopen(urllib.request.Request(u, method='HEAD', headers={'User-Agent': 'GeoStoryPack'}), timeout=8); return True
    except Exception as e: return 'HTTPError' in type(e).__name__ and getattr(e, 'code', 0) in (400, 403, 404, 405)
net = {'npm registry': 'https://registry.npmjs.org', 'AWS elevation tiles (real relief)': 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/3/4/4.png', 'NASA GIBS (satellite imagery)': 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/default/GoogleMapsCompatible_Level8/2/1/1.jpeg'}
for k, u in net.items(): ok = reach(u); rep.append(f'- network {k}: {"reachable" if ok else "BLOCKED"}'); print(f'  {k}: {"ok" if ok else "blocked"}')
rep.append('- map quality: ' + ('real elevation+bathymetry' if reach(list(net.values())[1]) else 'procedural relief inside REAL coastlines (still accurate shapes/borders)'))
# ---- selftest
step('Self-test (map plate -> 3D room -> character -> 2.5s preview)')
r = sh([sys.executable, os.path.join(ROOT, 'engine/tools/selftest.py')], env={**os.environ})
print(r.stdout[-900:], r.stderr[-600:])
ok = r.returncode == 0
if ok:
    d = json.loads(r.stdout[r.stdout.index('{'):]); rep.append(f"- selftest: OK  ({d['sec_per_frame_wall']} s/frame wall-clock on {os.cpu_count()} cores; {d['map_tier']})")
else: rep.append('- selftest: FAILED (see log above)')
open(os.path.join(ROOT, 'ENV-REPORT.md'), 'w').write('\n'.join(rep)); open(os.path.join(SETUP, 'READY.txt'), 'w').write('READY' if ok else 'NOT READY')
print('\n' + ('READY - the pack is installed and verified.' if ok else 'NOT READY - fix the errors above and re-run setup.')); sys.exit(0 if ok else 1)
