"""audio.py - quiet, natural SFX synth + mix. NO ambient bed (a constant drone sounds like a generator). Voice first, SFX ducked, loudness-normalised."""
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
SR = 44100; _rng = np.random.default_rng(3)
def env(n, a=.005, d=.2): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(d, 1e-4))
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
def noise(n): return _rng.standard_normal(n)
def sine(f, dur, fm=None): n = int(dur * SR); t = np.arange(n) / SR; f_ = f if fm is None else fm(t); return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(f_, n)) / SR)
def bell(f, dur=1.0, parts=((1, 1), (2.76, .4), (5.4, .15))):
    n = int(dur * SR); x = np.zeros(n)
    for m, a in parts: x += a * sine(f * m, dur) * np.exp(-np.arange(n) / SR * (4 + m * 1.4))
    return x * np.minimum(1, np.arange(n) / SR / .004)
def whoosh(dur=.45, f0=300, f1=1800, tone=0.0):   # short, soft, low-passed (no hiss)
    n = int(dur * SR); t = np.linspace(0, 1, n); x = noise(n); out = np.zeros(n); fc = f0 * (f1 / f0) ** t
    for i in range(0, n, 512): f = fc[min(n - 1, i + 256)]; seg = bp(x[max(0, i - 256):i + 512], f * .6, f * 1.5); out[i:i + 512] = seg[-len(out[i:i + 512]):]
    e = np.sin(np.pi * t) ** 2.2; out = lp(out * e, 4200) * 1.8
    return out + tone * sine(0, dur, lambda tt: 180 + 220 * tt / dur) * e * .25
def S(name):
    if name == 'pop': n = int(.1 * SR); return sine(0, .1, lambda t: 520 * np.exp(-t * 20) + 220) * env(n, .002, .04)
    if name == 'swish': return whoosh(.28, 700, 2600) * .7
    if name == 'whoosh': return whoosh(.5, 250, 1500, .6)
    if name == 'whoosh_big': return whoosh(.8, 160, 1200, .8)
    if name == 'tick': n = int(.03 * SR); return sine(1800, .03) * env(n, .001, .008)
    if name == 'ding': return bell(1175, 1.2) * .9
    if name == 'chime': 
        x = np.zeros(int(1.4 * SR))
        for d, f, g in ((0, 784, 1), (.1, 988, .7), (.2, 1318, .55)): b = bell(f, 1.1) * g; o = int(d * SR); x[o:o + len(b)] += b[:len(x) - o]
        return x * .6
    if name == 'sonar': 
        n = int(1.8 * SR); x = sine(1050, 1.8) * env(n, .004, .25); e2 = np.r_[np.zeros(int(.55 * SR)), x][:n] * .35; return x + e2
    if name == 'boom': n = int(1.6 * SR); return sine(0, 1.6, lambda t: 95 * np.exp(-t * 3.2) + 28) * env(n, .003, .45) * 1.2 + lp(noise(n), 380) * env(n, .001, .22) * 1.3
    if name == 'explode_small': n = int(.9 * SR); return sine(0, .9, lambda t: 130 * np.exp(-t * 5) + 40) * env(n, .002, .22) * 1.0 + lp(noise(n), 700) * env(n, .001, .12) * 1.1
    if name == 'missile': n = int(1.0 * SR); t = np.linspace(0, 1, n); return lp(noise(n) * t ** 1.4, 1600) * np.exp(-((t - .9) / .25) ** 2) * 1.6 + sine(0, 1.0, lambda tt: 220 + 520 * tt) * .08 * t
    if name == 'torpedo': n = int(1.6 * SR); t = np.linspace(0, 1, n); return sine(0, 1.6, lambda tt: 70 + 40 * tt) * np.sin(np.pi * t) ** .8 * .7
    if name == 'bubbles':
        n = int(1.3 * SR); x = np.zeros(n)
        for k in range(14): o = int(_rng.uniform(0, 1.1) * SR); f0 = _rng.uniform(500, 1200); b = sine(0, .08, lambda tt: f0 + 2600 * tt) * env(int(.08 * SR), .002, .03) * _rng.uniform(.3, .8); x[o:o + len(b)] += b[:n - o]
        return x * .5
    if name == 'jet': n = int(1.4 * SR); t = np.linspace(0, 1, n); return (lp(noise(n), 1400) * np.sin(np.pi * t) ** 1.5 * 1.1 + sine(0, 1.4, lambda tt: 700 - 380 * tt / 1.4) * np.sin(np.pi * t) * .09)
    if name == 'horn': n = int(1.2 * SR); t = np.arange(n) / SR; x = lp(np.sign(np.sin(2 * np.pi * 110 * t)) + .6 * np.sign(np.sin(2 * np.pi * 138 * t)), 600) * env(n, .06, .8) * .8; return x
    if name == 'bleat':
        n = int(.55 * SR); t = np.arange(n) / SR; f0 = 330 + 50 * np.sin(2 * np.pi * 14 * t); x = np.sin(2 * np.pi * np.cumsum(f0) / SR) + .5 * np.sin(4 * np.pi * np.cumsum(f0) / SR); x = bp(x, 500, 1800) * (.6 + .4 * np.sin(2 * np.pi * 22 * t)); return x * np.sin(np.pi * np.linspace(0, 1, n)) * .9
    if name == 'steps':
        x = np.zeros(int(1.4 * SR))
        for i in range(6): o = int(i * .22 * SR); b = lp(noise(int(.07 * SR)), 380) * env(int(.07 * SR), .001, .02) * 2.4; x[o:o + len(b)] += b
        return x * .7
    if name == 'flag': n = int(.9 * SR); t = np.arange(n) / SR; return lp(noise(n), 900) * (.5 + .5 * np.abs(np.sin(2 * np.pi * 7 * t))) * np.sin(np.pi * np.linspace(0, 1, n)) * .9
    if name == 'rifle': n = int(.22 * SR); return (lp(noise(n), 2400) * env(n, .0005, .03) * 1.4 + sine(0, .22, lambda t: 180 * np.exp(-t * 30) + 60) * env(n, .001, .06) * .6)
    if name == 'splash': n = int(.5 * SR); return lp(noise(n), 1800) * env(n, .002, .12) * .9
    if name == 'cheer': n = int(1.3 * SR); t = np.arange(n) / SR; return bp(noise(n), 600, 2000) * (.7 + .3 * np.sin(2 * np.pi * 17 * t)) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.2 * .9
    if name == 'paper': n = int(.18 * SR); return hp(lp(noise(n), 3500), 600) * env(n, .002, .05) * .6
    if name == 'thud': return sine(0, .25, lambda t: 80 * np.exp(-t * 9) + 40) * env(int(.25 * SR), .002, .1) * 1.1
    if name == 'wind_gust': return whoosh(1.2, 120, 700) * .8
    if name == 'heli':   # rotor thump: soft low pulses, swells in and out (no hiss)
        dur = 2.6; n = int(dur * SR); t = np.arange(n) / SR; ph = (t * 11.5) % 1.0; thump = np.exp(-ph * 9) * (1 + .3 * np.sin(2 * np.pi * 2 * t)); e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.3
        return (lp(noise(n), 260) * thump * 1.6 + sine(70, dur) * thump * .7 + lp(noise(n), 1300) * thump * .25) * e
    if name == 'swell':  # sea swell building and breaking on rock
        dur = 2.6; n = int(dur * SR); t = np.arange(n) / SR; rise = np.clip(t / 1.3, 0, 1) ** 2.2 * np.exp(-np.clip(t - 1.3, 0, None) / .55); body = lp(noise(n), 1100) * rise
        crash = lp(noise(n), 1800) * env(n, .001, .5) * np.r_[np.zeros(int(1.25 * SR)), np.ones(n - int(1.25 * SR))][:n] * 0; ccr = np.zeros(n); k = int(1.3 * SR); ccr[k:] = (lp(noise(n - k), 1700) * env(n - k, .004, .5) * 1.3 + sine(58, dur - 1.3) * env(n - k, .003, .28) * .8)
        return body * .9 + ccr
    if name == 'crash':
        n = int(1.4 * SR); return lp(noise(n), 1900) * env(n, .003, .38) * 1.3 + sine(0, 1.4, lambda tt: 64 * np.exp(-tt * 4) + 34) * env(n, .003, .22) * .9
    if name == 'hammer':  # metal tap on a plaque
        n = int(.42 * SR); x = np.zeros(n)
        for m, a, dc in ((1, 1, 14), (2.41, .5, 22), (3.9, .25, 30)): x += a * sine(1550 * m, .42) * np.exp(-np.arange(n) / SR * dc * 1.4)
        return x * np.minimum(1, np.arange(n) / SR / .0008) + hp(lp(noise(n), 5000), 900) * env(n, .0004, .012) * .6
    if name == 'rope': n = int(.9 * SR); t = np.arange(n) / SR; return bp(noise(n), 500, 1500) * (.4 + .6 * np.abs(np.sin(2 * np.pi * 9 * t))) * np.sin(np.pi * np.linspace(0, 1, n)) * .7
    if name == 'creak':
        n = int(1.1 * SR); t = np.arange(n) / SR; f = 190 + 70 * np.sin(2 * np.pi * 3.1 * t) + 90 * t; x = np.sin(2 * np.pi * np.cumsum(f) / SR) + .6 * np.sin(4 * np.pi * np.cumsum(f) / SR)
        return bp(x * (.5 + .5 * np.sign(np.sin(2 * np.pi * 31 * t))) + lp(noise(n), 400) * .2, 160, 900) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5 * .8
    if name == 'launch':  # missile launch: ignition thump, rising roar
        dur = 1.9; n = int(dur * SR); t = np.linspace(0, 1, n); roar = (lp(noise(n), 900) * (1 - t) + lp(noise(n), 2400) * t) * np.clip(t * 6, 0, 1) * np.exp(-((t - .35) / .5) ** 2) * 1.4
        return roar + sine(0, dur, lambda tt: 60 + 140 * tt) * env(n, .004, .9) * .45 + sine(52, dur) * env(n, .002, .12) * .9
    if name == 'gull':
        x = np.zeros(int(1.0 * SR))
        for d_, f0, dur in ((0, 1900, .34), (.42, 1700, .4)):
            n = int(dur * SR); t = np.arange(n) / SR; f = f0 - 700 * t / dur + 90 * np.sin(2 * np.pi * 26 * t); b = (np.sin(2 * np.pi * np.cumsum(f) / SR) + .4 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * t / dur) ** 1.3 * .6; o = int(d_ * SR); x[o:o + n] += b
        return bp(x, 700, 4200)
    if name == 'engine':  # small diesel chug
        dur = 2.2; n = int(dur * SR); t = np.arange(n) / SR; ph = (t * 7.2) % 1.0; ch = np.exp(-ph * 6); e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** .8
        return (lp(noise(n), 420) * ch * 1.3 + sine(78, dur) * ch * .6) * e
    if name in ('bell_c', 'bell_e', 'bell_g', 'bell_hi'): return bell({'bell_c': 523.25, 'bell_e': 659.25, 'bell_g': 783.99, 'bell_hi': 1046.5}[name], 1.5) * .9
    if name == 'riser':   # soft tonal rise for a zone / claim ring
        dur = 1.3; n = int(dur * SR); t = np.linspace(0, 1, n); return sine(0, dur, lambda tt: 330 * (1 + 1.6 * tt / dur)) * np.sin(np.pi * t) ** 1.6 * .5 + sine(0, dur, lambda tt: 495 * (1 + 1.6 * tt / dur)) * np.sin(np.pi * t) ** 2 * .25
    if name == 'flag_snap': n = int(.5 * SR); return lp(noise(n), 1100) * env(n, .003, .09) * 1.0 * (.6 + .4 * np.sign(np.sin(2 * np.pi * 14 * np.arange(n) / SR)))
    if name == 'zap_in':  n = int(.3 * SR); return sine(0, .3, lambda t: 900 - 700 * t / .3) * env(n, .002, .09) * .6
    if name == 'wave_soft':  # gentle surf under the beginning of a scene
        dur = 2.8; n = int(dur * SR); t = np.arange(n) / SR; return lp(noise(n), 700) * (.35 + .65 * np.sin(np.pi * t / dur) ** 2) * .8
    if name == 'seal':   # wax seal stamp: dull press + tiny squelch
        n = int(.5 * SR); return sine(0, .5, lambda t: 150 * np.exp(-t * 18) + 62) * env(n, .002, .09) * 1.0 + lp(noise(n), 700) * env(n, .001, .03) * .6
    if name == 'quill':  # quill scratching: short band-limited rasps
        n = int(1.1 * SR); x = np.zeros(n); t = np.arange(n) / SR
        for o, d_ in ((.02, .22), (.3, .18), (.55, .28), (.88, .15)): m = int(d_ * SR); i0 = int(o * SR); x[i0:i0 + m] += bp(noise(m), 1800, 5200) * np.sin(np.pi * np.linspace(0, 1, m)) ** 1.5 * (.5 + .5 * np.abs(np.sin(2 * np.pi * 23 * np.arange(m) / SR)))
        return x * .55
    if name == 'scroll': n = int(.8 * SR); t = np.arange(n) / SR; return hp(lp(noise(n), 3200), 700) * (.5 + .5 * np.abs(np.sin(2 * np.pi * 11 * t))) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.4 * .5
    if name == 'slice':  # blade sweep + low thud as a partition line cuts the map
        n = int(.9 * SR); t = np.linspace(0, 1, n); w_ = whoosh(.45, 900, 5200, 0) * .9; x = np.zeros(n); x[:len(w_)] += w_
        return x + sine(0, .9, lambda tt: 85 * np.exp(-tt * 7) + 38) * env(n, .003, .22) * .9
    if name == 'cello':  # slow bowed low swell: used when a country is lost
        dur = 2.6; n = int(dur * SR); t = np.arange(n) / SR; f0 = 98.0; x = sum(a_ * np.sin(2 * np.pi * f0 * k_ * t + k_) for k_, a_ in ((1, 1), (2, .5), (3, .33), (4, .2), (5, .12))) * (1 + .003 * np.sin(2 * np.pi * 5.5 * t))
        return lp(x, 1800) * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.6 * .8
    if name == 'drum_roll':
        dur = 1.5; n = int(dur * SR); x = np.zeros(n)
        for i in range(int(dur * 22)):
            o = int(i / 22 * SR); b = lp(noise(int(.06 * SR)), 1600) * env(int(.06 * SR), .0008, .016) * (.35 + .65 * i / (dur * 22)); x[o:o + len(b)] += b[:n - o]
        return x * 1.2
    if name == 'pluck':  # soft harp/piano-like pluck arpeggio for hope / the anthem
        x = np.zeros(int(2.2 * SR))
        for d_, f in ((0, 392), (.16, 494), (.32, 587), (.48, 784), (.7, 988)): b = (sine(f, 1.4) + .35 * sine(2 * f, 1.4) + .12 * sine(3 * f, 1.4)) * np.exp(-np.arange(int(1.4 * SR)) / SR * 3.3) * np.minimum(1, np.arange(int(1.4 * SR)) / SR / .004); o = int(d_ * SR); x[o:o + len(b)] += b[:len(x) - o]
        return x * .5
    if name == 'geiger':  # geiger-counter clicks for the new element
        n = int(1.6 * SR); x = np.zeros(n); r = np.random.default_rng(7); o = 0
        while o < n - 400: b = hp(lp(noise(160), 7000), 1500) * env(160, .0002, .004); x[o:o + 160] += b * (.6 + .4 * r.random()); o += int(r.exponential(.07) * SR) + 300
        return x * 1.4
    if name == 'clock':  # one soft clock tick
        n = int(.12 * SR); return (sine(2200, .12) * env(n, .0004, .012) * .6 + lp(noise(n), 3000) * env(n, .0003, .006) * .5)
    if name == 'church_bell':
        return bell(196, 3.2, ((1, 1), (2.0, .6), (2.4, .45), (3.0, .3), (4.1, .18))) * 1.1
    if name == 'crowd':  # distant crowd murmur / cheering swell
        n = int(2.2 * SR); t = np.arange(n) / SR; return bp(noise(n), 350, 1500) * (.6 + .4 * np.sin(2 * np.pi * 7 * t)) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.3 * .7
    if name == 'cannon': n = int(1.8 * SR); return sine(0, 1.8, lambda t: 72 * np.exp(-t * 4) + 30) * env(n, .003, .5) * 1.1 + lp(noise(n), 500) * env(n, .001, .3) * .9
    if name == 'sparkle': 
        x = np.zeros(int(1.2 * SR))
        for d_, f in ((0, 2093), (.07, 2637), (.14, 3136), (.22, 3951)): b = sine(f, .5) * np.exp(-np.arange(int(.5 * SR)) / SR * 9) * .4; o = int(d_ * SR); x[o:o + len(b)] += b
        return x
    raise KeyError(name)
def mix(spec, voice_path, out_path, total, sfx_scale=.30, duck=.55):
    N = int(total * SR); v, vsr = sf.read(voice_path); v = v.mean(axis=1) if v.ndim > 1 else v; v = resample_poly(v, SR, vsr); v = v / (np.abs(v).max() + 1e-9) * .85
    sfx = np.zeros(N)
    for c in spec.get('sfx', []):
        try: x = S(c['name'])
        except KeyError: print('unknown sfx', c['name']); continue
        if x.size == 0 or np.abs(x).max() < 1e-9: continue
        x = x / (np.abs(x).max() + 1e-9) * c.get('gain', .5) * sfx_scale; x = hp(x, 45); o = int(max(0, c['t']) * SR)
        if o < N: m = min(len(x), N - o); sfx[o:o + m] += x[:m]
    venv = np.convolve(np.abs(v), np.ones(int(.08 * SR)) / int(.08 * SR), 'same'); venv = np.clip(venv / (venv.max() * .35 + 1e-9), 0, 1); dk = 1 - duck * np.r_[venv, np.zeros(max(0, N - len(venv)))][:N]; sfx *= dk
    vv = np.zeros(N); vv[:min(N, len(v))] = v[:N]; out = vv + sfx; fade = np.ones(N); fade[-int(.5 * SR):] = np.linspace(1, 0, int(.5 * SR)); out *= fade; out = out / np.abs(out).max() * .9
    st = np.stack([out, out], 1); sf.write(out_path, st.astype(np.float32), SR); return out_path
