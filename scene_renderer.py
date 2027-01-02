"""Render any validated, layered vector-style scene JSON into a simple drawing tutorial MP4.

Scene coordinates are normalized (0..1). Each part is a closed polygon path,
drawn in order, then shaded and animated with optional keyframes.
"""
import argparse
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from validate_scene import validate

W, H, FPS, DURATION = 720, 1280, 30, 16
BG = "#faf8ef"
INK = "#40534b"


def font(size):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)


def interpolate_keyframes(keys, t):
    if not keys:
        return 0.0, 0.0, 0.0
    if t <= keys[0]["t"]:
        k = keys[0]
        return k.get("dx", 0), k.get("dy", 0), k.get("angle", 0)
    for left, right in zip(keys, keys[1:]):
        if t <= right["t"]:
            span = right["t"] - left["t"]
            q = (t - left["t"]) / span
            return tuple(left.get(key, 0) * (1-q) + right.get(key, 0) * q
                         for key in ("dx", "dy", "angle"))
    k = keys[-1]
    return k.get("dx", 0), k.get("dy", 0), k.get("angle", 0)


def transformed(points, dx, dy, angle):
    pts = np.asarray(points, dtype=float).copy()
    cx, cy = pts.mean(axis=0)
    theta = math.radians(angle)
    co, si = math.cos(theta), math.sin(theta)
    x, y = pts[:, 0] - cx, pts[:, 1] - cy
    pts[:, 0] = cx + x * co - y * si + dx
    pts[:, 1] = cy + x * si + y * co + dy
    return [tuple(p) for p in pts]


def shade_part(im, pts, color, strength=0.13):
    x0 = max(0, int(min(x for x, _ in pts)))
    y0 = max(0, int(min(y for _, y in pts)))
    x1 = min(W, int(max(x for x, _ in pts)) + 2)
    y1 = min(H, int(max(y for _, y in pts)) + 2)
    if x1 <= x0 or y1 <= y0:
        return
    mask = Image.new("L", (x1-x0, y1-y0), 0)
    ImageDraw.Draw(mask).polygon([(x-x0, y-y0) for x, y in pts], fill=255)
    yy, xx = np.mgrid[0:y1-y0, 0:x1-x0]
    light = 1.12 - strength * (yy/max(1, y1-y0) + xx/max(1, x1-x0)) / 2
    rgb = np.array([int(color[i:i+2], 16) for i in (1, 3, 5)])
    pixels = np.clip(rgb[None, None, :] * light[:, :, None], 0, 255).astype(np.uint8)
    im.paste(Image.fromarray(pixels), (x0, y0), mask)


def render(scene, output):
    parts = scene["parts"]
    paths = []
    total = 0.0
    for part in parts:
        pts = [(float(x)*W, float(y)*H) for x, y in part["points"]]
        lengths = [0.0]
        for a, b in zip(pts, pts[1:]):
            lengths.append(lengths[-1] + math.dist(a, b))
        length = max(lengths[-1], 1.0)
        paths.append((part, pts, lengths, length))
        total += length

    title = font(48)
    small = font(26)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-preset", "veryfast", output],
        stdin=subprocess.PIPE
    )

    for frame in range(FPS * DURATION):
        t = frame / FPS
        motion_t = max(0.0, min(1.0, (t - 10.0) / 6.0))
        progress = min(1.0, t / 7.5)
        coloured = max(0.0, min(1.0, (t - 7.5) / 2.5))
        im = Image.new("RGB", (W, H), BG)
        draw = ImageDraw.Draw(im)
        draw.text((W//2, 115), "DRAW STEP BY STEP", font=small, fill="#668274", anchor="mm")
        draw.text((W//2, 185), scene["topic"], font=title, fill="#354d43", anchor="mm")

        consumed = 0.0
        for part, base_pts, lengths, length in paths:
            local = max(0.0, min(1.0, (progress * total - consumed) / length))
            consumed += length
            dx = dy = angle = 0.0
            if t >= 10.0:
                kdx, kdy, angle = interpolate_keyframes(part.get("keyframes", []), motion_t)
                dx, dy = kdx * W, kdy * H
                if not part.get("keyframes"):
                    phase = motion_t * math.tau
                    dx = 0.008 * W * math.sin(phase)
                    dy = 0.006 * H * math.sin(phase * 2)
            pts = transformed(base_pts, dx, dy, angle)
            visible_length = local * length
            visible = []
            for i in range(len(pts)-1):
                if lengths[i] >= visible_length:
                    break
                visible.append(pts[i])
                if lengths[i+1] > visible_length:
                    ratio = (visible_length-lengths[i]) / max(1e-6, lengths[i+1]-lengths[i])
                    a, b = pts[i], pts[i+1]
                    visible.append((a[0]+(b[0]-a[0])*ratio, a[1]+(b[1]-a[1])*ratio))
                    break
            if len(visible) < 2:
                continue
            if local >= 1.0 and coloured > 0:
                shade_part(im, pts, part["color"], float(part.get("shade", 0.13)))
                draw = ImageDraw.Draw(im)
                if part.get("highlight", False):
                    cx = sum(x for x, _ in pts) / len(pts)
                    cy = sum(y for _, y in pts) / len(pts)
                    draw.ellipse((cx-18, cy-32, cx+8, cy-6), fill="#ffffff")
            draw = ImageDraw.Draw(im)
            draw.line(visible, fill=INK, width=5, joint="curve")
            if local < 1.0:
                x, y = visible[-1]
                draw.ellipse((x-5, y-5, x+5, y+5), fill="#c49b73")

        draw.text((W//2, 1110),
                  "Drawing..." if t < 7.5 else
                  "Adding colour..." if t < 10 else
                  "Watch your drawing come alive!", font=small,
                  fill="#526e63", anchor="mm")
        try:
            proc.stdin.write(im.tobytes())
        except BrokenPipeError:
            raise RuntimeError("FFmpeg stopped before the render completed")

    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("FFmpeg render failed")
    Path("caption.txt").write_text(
        f"Learn to draw {scene['topic']}! #Drawing #Art #Animation"
    )
    Path("selected_topic.txt").write_text(scene["topic"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scene", default="sample_scene.json")
    parser.add_argument("--output", default="video.mp4")
    args = parser.parse_args()
    scene = json.loads(Path(args.scene).read_text())
    validate(scene)
    render(scene, args.output)
    print(f"Rendered validated scene: {scene['topic']}")


if __name__ == "__main__":
    main()
