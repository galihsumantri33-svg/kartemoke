#!/usr/bin/env python3
"""Synthetic kartem-like render benchmark: 1080x1920, 30fps, PIL paste + ffmpeg x264."""
import math, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 15
OUT = sys.argv[2] if len(sys.argv) > 2 else "benchmark-render.mp4"

# background gradient + blocks
bg = Image.new("RGB", (W, H), (24, 18, 54))
d = ImageDraw.Draw(bg)
for y in range(H):
    c = (24 + int(40 * y / H), 18 + int(20 * y / H), 54 + int(60 * y / H))
    d.line([(0, y), (W, y)], fill=c)
for i in range(40):
    x, y = (i * 173) % W, (i * 291) % 900
    d.rectangle([x, y, x + 90, y + 90], fill=(52, 44, 96))

def sprite(color, w=420, h=560):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([60, 40, w - 60, 300], 40, fill=color + (255,))
    dd.rounded_rectangle([90, 300, w - 90, h - 40], 30, fill=(240, 240, 240, 255))
    dd.ellipse([130, 130, 180, 190], fill=(20, 20, 30, 255))
    dd.ellipse([w - 180, 130, w - 130, 190], fill=(20, 20, 30, 255))
    dd.arc([150, 170, w - 150, 270], 15, 165, fill=(20, 20, 30, 255), width=10)
    return im

sprites = [sprite((255, 193, 7)), sprite((240, 98, 186)), sprite((140, 200, 255))]
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
except Exception:
    font = ImageFont.load_default()

# silent stereo audio via ffmpeg sine, muxed like real renders
proc = subprocess.Popen(
    ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100",
     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
     "-c:a", "aac", "-b:a", "160k", "-shortest", OUT],
    stdin=subprocess.PIPE)

start = time.time()
frames = int(SECONDS * FPS)
for f in range(frames):
    t = f / FPS
    frame = bg.copy()
    for i, sp in enumerate(sprites):
        scale = 1 + 0.08 * math.sin(t * 3 + i)
        im = sp.resize((int(sp.width * scale), int(sp.height * scale)), Image.LANCZOS)
        if i == 2:
            sil = Image.new("RGBA", im.size, (150, 140, 255, 0))
            sil.putalpha(im.getchannel("A").point(lambda a: int(a * 0.5)))
            sil = sil.filter(ImageFilter.GaussianBlur(15))
            frame.paste(sil, (int(760 - im.width / 2), int(1250 - im.height)), sil)
        cx = [250, 540, 800][i] + int(30 * math.sin(t * 2 + i * 2))
        feet = 1500 - int(25 * abs(math.sin(t * 4 + i)))
        frame.paste(im, (int(cx - im.width / 2), feet - im.height), im)
    dd = ImageDraw.Draw(frame, "RGBA")
    dd.rounded_rectangle([70, 1580, W - 70, 1760], 28, fill=(18, 12, 44, 235), outline=(0, 229, 255, 255), width=5)
    dd.text((W // 2, 1625), f"Benchmark render kartem {t:.1f}s", font=font, anchor="ma", fill=(255, 255, 255, 255))
    proc.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
proc.stdin.close()
proc.wait()
elapsed = time.time() - start
print(f"BENCHMARK seconds={SECONDS} frames={frames} elapsed={elapsed:.2f} fps_render={frames/elapsed:.2f} out={OUT} size={os.path.getsize(OUT)}")
