#!/usr/bin/env python3
"""align_words.py voice.wav script.txt words.json
Word timestamps for the user's voiceover. 1) forced alignment with pocketsphinx (best); 2) fallback: speech/silence detection + proportional syllable timing.
Output: [{"word","start","end"}] seconds, one entry per script word (script words are kept exactly)."""
import sys, os, re, json, wave, subprocess, math
import numpy as np
wav, scr, out = sys.argv[1:4]
text = open(scr, encoding='utf-8').read(); disp = re.findall(r"[A-Za-z0-9][A-Za-z0-9'’.\-]*", text.replace('(', ' ').replace(')', ' ')); disp = [w.rstrip('.-') for w in disp]
def forced():
    from pocketsphinx import Decoder, get_model_path
    mp = get_model_path(); d = Decoder(hmm=os.path.join(mp, 'en-us/en-us'), lm=os.path.join(mp, 'en-us/en-us.lm.bin'), dict=os.path.join(mp, 'en-us/cmudict-en-us.dict'), samprate=16000, loglevel='FATAL')
    over = json.load(open(os.path.join(os.path.dirname(scr), 'spoken.json'))) if os.path.exists(os.path.join(os.path.dirname(scr), 'spoken.json')) else {}
    toks, owner = [], []
    for i, w in enumerate(disp):
        s = over.get(w, w).lower().replace('’', "'")
        for t in s.split(): toks.append(t); owner.append(i)
    unk = [t for t in set(toks) if d.lookup_word(t) is None]
    if unk: raise RuntimeError('unknown words (add spelled-out forms to spoken.json): ' + ','.join(unk[:20]))
    tmp = out + '.16k.wav'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', wav, '-ar', '16000', '-ac', '1', tmp], check=True); raw = wave.open(tmp).readframes(10 ** 9); os.remove(tmp)
    d.set_align_text(' '.join(toks)); d.start_utt(); d.process_raw(raw, full_utt=True); d.end_utt()
    segs = [(s.word, s.start_frame, s.end_frame) for s in d.seg() if s.word not in ('<s>', '</s>', '<sil>', '[NOISE]', '[SPEECH]')]
    if len(segs) != len(toks): raise RuntimeError(f'alignment mismatch {len(segs)} vs {len(toks)}')
    words = {}
    for (w, a, b), o in zip(segs, owner):
        st, en = a / 100, (b + 1) / 100
        if o in words: words[o][2] = en
        else: words[o] = [disp[o], st, en]
    return [{'word': v[0], 'start': round(v[1], 3), 'end': round(v[2], 3)} for k, v in sorted(words.items())]
def fallback():
    tmp = out + '.16k.wav'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', wav, '-ar', '16000', '-ac', '1', tmp], check=True); raw = np.frombuffer(wave.open(tmp).readframes(10 ** 9), np.int16).astype(np.float32); os.remove(tmp)
    hop = 160; n = len(raw) // hop; e = np.array([np.sqrt(np.mean(raw[i * hop:(i + 1) * hop] ** 2)) for i in range(n)]); thr = max(80.0, e.max() * .04); sp = e > thr
    idx = np.nonzero(sp)[0]; t0, t1 = idx[0] / 100, (idx[-1] + 1) / 100
    syl = lambda w: max(1, len(re.findall(r'[aeiouy]+', w.lower()))); weights = np.array([syl(w) + (.6 if w[-1:] in ',;' else 0) for w in disp], float); cum = np.r_[0, np.cumsum(weights)] / weights.sum()
    # distribute over speech-only time (skip long silences)
    speech_t = np.cumsum(sp) / 100.0; tot = speech_t[-1]; res = []
    for i, w in enumerate(disp):
        a = np.searchsorted(speech_t, cum[i] * tot) / 100; b = np.searchsorted(speech_t, cum[i + 1] * tot) / 100; res.append({'word': w, 'start': round(a, 3), 'end': round(max(b, a + .05), 3)})
    return res
try: res = forced(); print(f'forced alignment OK: {len(res)} words, last end {res[-1]["end"]}s')
except Exception as ex: print('forced alignment unavailable ->', ex, '\n   using fallback timing (good to ~0.15 s)'); res = fallback()
json.dump(res, open(out, 'w'), indent=1)
