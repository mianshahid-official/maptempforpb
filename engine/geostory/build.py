#!/usr/bin/env python3
"""build.py - render a scenes.json into an mp4.
   python3 -m geostory.build workspace/<project>/scenes.json --voice voiceover.wav --out out.mp4 [--preview] [--procs 4] [--frames A B]
   Needs: workspace/<project>/{plates,envs,characters}/ (see docs).  ffmpeg must be on PATH."""
import os, sys, json, argparse, subprocess, math, time
from multiprocessing import Pool
import numpy as np, cv2, soundfile as sf
from . import core, scene, audio
_G = {}
def _init(spec_path, root):
    spec = json.load(open(spec_path)); core.set_format(spec['format'], spec.get('fps', 30), spec.get('ssaa', 1.0)); scene.W, scene.H = core.W, core.H; scene.K = core.K
    import importlib; [setattr(m, 'W', core.W) or setattr(m, 'H', core.H) for m in (scene,)]
    _G['spec'] = spec; _G['ctx'] = {'ws': scene.Workspace(root), 'ship': core.load_sprite(os.path.join(os.path.dirname(core.HERE), 'geostory/assets/ship.png'), .4, crop=False), 'plane': core.load_sprite(os.path.join(os.path.dirname(core.HERE), 'geostory/assets/plane.png'), .5, crop=False)}
def _job(args):
    f, outdir = args
    if os.path.exists(f'{outdir}/{f:05d}.jpg') and not _G['spec'].get('force'): return f   # resume: skip finished frames
    im = scene.frame_at(_G['spec'], f, _G['ctx'])
    if _G['spec'].get('ssaa', 1.0) != 1.0: tw, th = core.FMT[_G['spec']['format']]; im = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'{outdir}/{f:05d}.jpg', im[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 97]); return f
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('spec'); ap.add_argument('--voice', default=None); ap.add_argument('--out', default=None); ap.add_argument('--procs', type=int, default=max(1, (os.cpu_count() or 2) - 0)); ap.add_argument('--preview', action='store_true', help='every 3rd frame, 10 fps'); ap.add_argument('--ssaa', type=float, default=None, help='supersampling factor (final: 2.0 = renders 4K, delivers 1080p)'); ap.add_argument('--frames', nargs=2, type=int); ap.add_argument('--crf', type=int, default=18); ap.add_argument('--force', action='store_true', help='re-render existing frames'); a = ap.parse_args()
    root = os.path.dirname(os.path.abspath(a.spec)); spec = json.load(open(a.spec)); voice = a.voice or os.path.join(root, spec.get('voice', 'voiceover.wav')); info = sf.info(voice); dur = info.frames / info.samplerate + spec.get('tail', 1.0); spec['duration'] = dur; spec['force'] = a.force; spec['ssaa'] = a.ssaa if a.ssaa is not None else (1.0 if a.preview else spec.get('ssaa', 1.0))
    json.dump(spec, open(os.path.join(root, '.spec_resolved.json'), 'w')); fps = spec.get('fps', 30); nf = int(math.ceil(dur * fps)); step = 3 if a.preview else 1
    frames = list(range(a.frames[0], a.frames[1])) if a.frames else list(range(0, nf, step)); outdir = os.path.join(root, 'frames_preview' if a.preview else 'frames'); os.makedirs(outdir, exist_ok=True)
    t0 = time.time(); resolved = os.path.join(root, '.spec_resolved.json')
    with Pool(a.procs, initializer=_init, initargs=(resolved, root)) as p:
        for i, _ in enumerate(p.imap_unordered(_job, [(f, outdir) for f in frames], chunksize=2)):
            if i % 30 == 0: print(f'  frames {i}/{len(frames)}  {time.time() - t0:.0f}s', flush=True)
    mixp = os.path.join(root, 'mix.wav'); audio.mix(spec, voice, mixp, dur); out = a.out or os.path.join(root, 'final_preview.mp4' if a.preview else 'final.mp4')
    if os.name == 'nt' and a.preview:
        lst = os.path.join(root, 'preview_list.txt')
        with open(lst, 'w') as lf:
            for f in sorted(frames): lf.write("file '" + os.path.join(outdir, f'{f:05d}.jpg').replace('\\', '/') + f"'\nduration {step/fps:.6f}\n")
        inp = ['-f', 'concat', '-safe', '0', '-i', lst]
    elif os.name == 'nt':
        inp = ['-framerate', str(fps / step), '-start_number', '0', '-i', os.path.join(outdir, '%05d.jpg')]
    else:
        inp = ['-framerate', str(fps / step), '-pattern_type', 'glob', '-i', f'{outdir}/*.jpg']
    cmd = ['ffmpeg', '-v', 'error', '-y'] + inp + ['-i', mixp, '-c:v', 'libx264', '-preset', 'veryfast' if a.preview else 'slow', '-crf', str(30 if a.preview else a.crf), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-shortest', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)
    print('done', out, f'{time.time() - t0:.0f}s')
if __name__ == '__main__': main()
