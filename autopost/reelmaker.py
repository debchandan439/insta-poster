"""Turns the ad into a 7-second vertical video (slow zoom, text slides up)."""
import math
import random
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageFilter
from . import config as C

W, H, FPS, SEC = 1080, 1920, 30, 7


def _ease(t):
    return 1 - (1 - t) ** 3


STYLES = ["zoom_in", "zoom_out", "pan_left", "pan_right", "drift_up", "pulse", "slide_in"]


def _motion(style, t):
    """returns (zoom, dx, dy) of the picture at time t (0..1)"""
    if style == "zoom_out":
        return 1.12 - 0.12 * _ease(t), 0, 0
    if style in ("pan_left", "pan_right"):
        d = 1 if style == "pan_right" else -1
        return 1.10, d * (-50 + 100 * t), 0
    if style == "drift_up":
        return 1.08, 0, 40 - 80 * t
    if style == "pulse":
        return 1.03 + 0.03 * math.sin(2 * math.pi * t * 3), 0, 0
    return 1.0 + 0.10 * _ease(t), 0, 0          # zoom_in and slide_in


def make(photo, band, out, style=None):
    style = style or getattr(C, "REEL_STYLE", "mix")
    if style not in STYLES:
        style = random.choice(STYLES)
    print("reel style:", style)
    n = FPS * SEC
    ph, bh = photo.height, band.height
    top = (H - ph - bh) // 2
    bg = photo.copy()
    r = H / bg.height
    bg = bg.resize((int(bg.width * r) + 1, H))
    bg = bg.crop(((bg.width - W) // 2, 0, (bg.width - W) // 2 + W, H)).filter(ImageFilter.GaussianBlur(40))
    work = Path(tempfile.mkdtemp())
    try:
        for i in range(n):
            t = i / (n - 1)
            z, dx, dy = _motion(style, t)
            w, h = int(W * z), int(ph * z)
            p = photo.resize((w, h), Image.BILINEAR)
            mx, my = (w - W) // 2, (h - ph) // 2
            cx0 = (w - W) // 2 + int(max(-mx, min(mx, dx)))
            cy0 = (h - ph) // 2 + int(max(-my, min(my, dy)))
            p = p.crop((cx0, cy0, cx0 + W, cy0 + ph))
            fr = bg.copy()
            px = 0
            if style == "slide_in":                 # the poster slides in from the right
                px = int((1 - _ease(min(i / FPS / 0.7, 1))) * W)
            fr.paste(p, (px, top))
            s = min(max((i / FPS - 1.0) / 0.8, 0), 1)
            fr.paste(band, (0, top + ph + int((1 - _ease(s)) * 400)))
            fr.save(work / f"f{i:04d}.jpg", quality=92)
            if i == int(FPS * 3.5):   # cover picture: a frame where the whole ad is visible (not black)
                fr.save(Path(out).parent / "cover.jpg", quality=92)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-framerate", str(FPS), "-i", str(work / "f%04d.jpg"),
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",  # silent audio track (Instagram is happier with one)
            "-vf", f"fade=t=out:st={SEC - 0.4}:d=0.4",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(out),
        ], check=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
