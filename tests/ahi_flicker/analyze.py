#!/usr/bin/env python3
"""Measure AHI presentation from a 60 fps screen capture.

For each frame: crop the ladder area, compare with the previous frame.
Reports: hold-time histogram (refreshes a frame stays unchanged), update rate,
and the per-frame vertical position of the brightest ladder row (motion steps).
Usage: analyze.py capture.mkv [--crop x,y,w,h] [--out prefix]
"""
import argparse, sys
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("--crop", default="660,240,600,500")
ap.add_argument("--thresh", type=float, default=30, help="pixels with abs diff >40 needed to count as 'changed'")
ap.add_argument("--out", default="")
a = ap.parse_args()
x, y, w, h = map(int, a.crop.split(","))

cap = cv2.VideoCapture(a.video)
fps = cap.get(cv2.CAP_PROP_FPS)
prev = None
holds = []
run = 0
diffs = []
bright = []  # mean brightness of white-ish pixels in crop, to spot intensity shimmer
n = 0
while True:
    ok, f = cap.read()
    if not ok:
        break
    g = cv2.cvtColor(f[y:y+h, x:x+w], cv2.COLOR_BGR2GRAY).astype(np.int16)
    mask = g > 180
    bright.append(float(mask.sum()))
    if prev is not None:
        d = float(np.count_nonzero(np.abs(g - prev) > 40))
        diffs.append(d)
        if d > a.thresh:
            holds.append(run)
            run = 1
        else:
            run += 1
    else:
        run = 1
    prev = g
    n += 1
holds.append(run)
holds = np.array(holds)
dur = n / fps
print(f"frames={n} fps={fps:.1f} duration={dur:.1f}s")
print(f"distinct OSD frames presented: {len(holds)} ({len(holds)/dur:.1f}/s)")
print("hold time (refreshes)  count   share")
vals, cnt = np.unique(holds, return_counts=True)
for v, c in zip(vals, cnt):
    print(f"  {int(v):2d} ({int(v)*1000/fps:5.0f} ms)      {int(c):4d}  {100*c/len(holds):5.1f}%")
print(f"hold ms: median={np.median(holds)*1000/fps:.0f} p90={np.percentile(holds,90)*1000/fps:.0f} max={holds.max()*1000/fps:.0f}")
b = np.array(bright)
print(f"bright-pixel count in ladder area: mean={b.mean():.0f} std={b.std():.0f} (std/mean={b.std()/max(b.mean(),1):.2f})")
if a.out:
    np.savetxt(a.out + "_holds.txt", holds, fmt="%d")
    np.savetxt(a.out + "_diffs.txt", np.array(diffs), fmt="%.2f")
