"""Make a small watermark with a TRULY transparent background from a logo
(handles logos on white and logos whose transparent pixels hide black RGB).
  watermark.py LOGO OUT.png [--width 250]
Never .convert('RGB') a logo - that turns transparent areas black.
"""
import argparse
import numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument("logo"); ap.add_argument("out"); ap.add_argument("--width", type=int, default=250)
a = ap.parse_args()
im = Image.open(a.logo).convert("RGBA"); arr = np.asarray(im).astype(float); rgb = arr[..., :3]
white = np.clip((255 - rgb.min(2)) * 3, 0, 255); al = np.minimum(arr[..., 3], white)
f = np.clip(al / 255, 1e-3, 1)[..., None]; rgb = np.clip((rgb - 255 * (1 - f)) / f, 0, 255)  # remove white fringe
img = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8))
img = img.crop(Image.fromarray(al.astype(np.uint8)).point(lambda v: 255 if v > 40 else 0).getbbox())
img.thumbnail((a.width, a.width), Image.LANCZOS); img.save(a.out); print(a.out, img.size)
