#!/usr/bin/env python3
"""qa.py <project_dir>  - contact sheet + black-frame + loudness + duration checks of <project>/final*.mp4 (or frames/)."""
import sys, os, glob, subprocess, json, re
import numpy as np, cv2
root = sys.argv[1]; mp4 = sorted(glob.glob(os.path.join(root, 'final*.mp4')))[-1] if glob.glob(os.path.join(root, 'final*.mp4')) else None
fd = os.path.join(root, 'frames'); fs = sorted(glob.glob(os.path.join(fd, '*.jpg'))) or sorted(glob.glob(os.path.join(root, 'frames_preview', '*.jpg')))
assert fs, 'no frames found'; n = len(fs); pick = [fs[int(i * (n - 1) / 23)] for i in range(24)]; im0 = cv2.imread(pick[0]); h, w = im0.shape[:2]; tw = 480; th = int(480 * h / w)
sheet = np.zeros((4 * th, 6 * tw, 3), np.uint8)
for i, p in enumerate(pick): sheet[(i // 6) * th:(i // 6 + 1) * th, (i % 6) * tw:(i % 6 + 1) * tw] = cv2.resize(cv2.imread(p), (tw, th), interpolation=cv2.INTER_AREA)
cv2.imwrite(os.path.join(root, 'qa_sheet.jpg'), sheet); print('contact sheet ->', os.path.join(root, 'qa_sheet.jpg'))
dark = []; prev = None; stuck = 0
for i, p in enumerate(fs[::3]):
    im = cv2.imread(p, 0); m = im.mean()
    if m < 6 and 3 < i < len(fs[::3]) - 6: dark.append(os.path.basename(p))
    if prev is not None and np.abs(im.astype(int) - prev.astype(int)).mean() < .02: stuck += 1
    prev = im
print('dark frames (excl. fades):', len(dark), dark[:5]); print('frozen samples:', stuck, '(>8 in a row = something is not moving)' if stuck > 8 else '')
if mp4:
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mp4, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r); print('integrated loudness:', m[-1] if m else '?', 'LUFS (target -14)')
    d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', mp4], capture_output=True, text=True).stdout.strip(); print('duration', d, 's')
