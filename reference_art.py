"""Free reference-image drawing: trace real boundaries/detail, then reveal the same artwork."""
import argparse
import io
import json
import math
import os
import random
import re
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
PAPER = (250, 248, 242)
API = "https://collectionapi.metmuseum.org/public/collection/"
QUERIES = ("bird", "butterfly", "fish", "flower", "shell", "insect", "horse",
           "fruit", "rabbit", "orchid", "parrot", "turtle", "cat", "dog", "squirrel")
BAD_TITLE = re.compile(r"\b(studies|landscape|album|sheet|book|page|pattern|design|fragment|cigarette|textile|panel|vase|bowl|plate|ornament|portrait|manuscript|pavilion|gathering|festival|harvest|story|illustration|women|woman|man|men|figure|figures|boy|girl|child|children|sitting|saint|angel|myth|battle|scene|cigarettes|fashion|dress|costume|decorative|ornamental|sketchbook)\b", re.I)


def download(url):
    req = urllib.request.Request(url, headers={"User-Agent": "WorldAnimationGenerator/2.0 (educational open-access art)"})
    with urllib.request.urlopen(req, timeout=20) as response:
        data = response.read(25_000_001)
    if len(data) > 25_000_000:
        raise ValueError("Reference too large")
    return data


def get_json(url):
    return json.loads(download(url))


def fit_reference(image, isolate=False):
    image = ImageOps.exif_transpose(image).convert("RGB")
    if min(image.size) < 320:
        raise ValueError("Low resolution reference")
    image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
    a = np.asarray(image)
    if isolate:
        # Remove the scanned paper/background, not the subject. Reject
        # references that cannot be isolated confidently.
        small = ImageOps.contain(image,(850,850),Image.Resampling.LANCZOS)
        b = np.asarray(small).copy()
        bh,bw = b.shape[:2]
        mx,my = max(4,bw//20),max(4,bh//20)
        segmentation = np.zeros((bh,bw),np.uint8)
        cv2.setRNGSeed(15)
        cv2.grabCut(b,segmentation,(mx,my,bw-2*mx,bh-2*my),
                    np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),3,cv2.GC_INIT_WITH_RECT)
        foreground = np.isin(segmentation,(cv2.GC_FGD,cv2.GC_PR_FGD)).astype(np.uint8)
        count,labels,stats,_ = cv2.connectedComponentsWithStats(foreground,8)
        if count<2:
            raise ValueError("No distinct subject")
        largest = int(np.argmax(stats[1:,cv2.CC_STAT_AREA])+1)
        fraction = stats[largest,cv2.CC_STAT_AREA]/foreground.size
        if not .08 <= fraction <= .68:
            raise ValueError("Source not a clean standalone subject")
        mask = ((labels==largest)*255).astype(np.uint8)
        # Fill enclosed holes (white feathers/petals should remain original).
        contours,_ = cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(mask,contours,-1,255,cv2.FILLED)
        mask = cv2.resize(mask,image.size,interpolation=cv2.INTER_LINEAR).astype(np.float32)/255
        a = (a*mask[...,None]+np.array(PAPER)*(1-mask[...,None])).astype(np.uint8)
        image = Image.fromarray(a)
    # Crop only nearly white margins, never approximate the subject as shapes.
    mask = (a.min(axis=2) < 215) & ((a.max(axis=2)-a.min(axis=2) > 14) | (a.mean(axis=2) < 180))
    y, x = np.where(mask)
    if len(x) < 500:
        raise ValueError("Blank reference")
    pad = 18
    image = image.crop((max(0, x.min()-pad), max(0, y.min()-pad),
                        min(image.width, x.max()+pad+1), min(image.height, y.max()+pad+1)))
    image.thumbnail((900, 1090), Image.Resampling.LANCZOS)
    if max(image.size) < 650:
        image = ImageOps.contain(image, (900, 1090), Image.Resampling.LANCZOS)
    # Preserve the aspect ratio and all visible source details.
    return image


def extract_paths(image):
    rgb = np.asarray(image)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    smooth = cv2.bilateralFilter(gray, 5, 30, 30)
    edges = cv2.Canny(smooth, 32, 80, L2gradient=True)
    # Colour boundaries can be invisible in grayscale.
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    for channel in (1, 2):
        edges |= cv2.Canny(cv2.GaussianBlur(lab[:, :, channel], (3, 3), 0), 24, 60)
    edges[:3] = edges[-3:] = 0
    edges[:, :3] = edges[:, -3:] = 0
    density = np.count_nonzero(edges) / edges.size
    if not 0.004 <= density <= 0.23:
        raise ValueError(f"Unsuitable edge density: {density:.3f}")
    # Walk thin edge pixels once. Unlike tracing the two sides of a filled
    # contour, this produces single continuous pencil strokes.
    points = set(zip(*np.nonzero(edges)))
    paths = []
    neighbors = ((0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1))
    def adjacent(p):
        y, x = p
        for dy, dx in neighbors:
            q = (y+dy, x+dx)
            if q in points:
                yield q
    starts = sorted(points, key=lambda p: (sum(1 for _ in adjacent(p)) != 1, p))
    for start in starts:
        if start not in points:
            continue
        current = start
        line = [current]
        points.remove(current)
        previous = None
        while True:
            choices = list(adjacent(current))
            if not choices:
                break
            if previous is not None:
                dy, dx = current[0]-previous[0], current[1]-previous[1]
                choices.sort(key=lambda p: (-(dy*(p[0]-current[0])+dx*(p[1]-current[1])) /
                                            math.hypot(p[0]-current[0], p[1]-current[1]), p))
            nxt = choices[0]
            points.remove(nxt)
            previous, current = current, nxt
            line.append(current)
        if len(line) >= 4:
            paths.append(np.array([(x,y) for y,x in line], dtype=np.int32))
    # Main silhouettes first; then the smaller internal detail across the object.
    paths.sort(key=lambda p: (-len(p), int(p[0,1]), int(p[0,0])))
    total = sum(map(len, paths))
    if len(paths) < 25 or total < 2400:
        raise ValueError("Reference lacks enough genuine contour/detail strokes")
    return paths


def choose_reference(used, seed):
    rng = random.Random(seed)
    used = {str(s).casefold() for s in used}
    # Start with a visually reviewed reference and do not repeat it.
    if "bird" not in used and "met:36043" not in used:
        try:
            obj = get_json(API+"v1/objects/36043")
            if obj.get("isPublicDomain"):
                ref = fit_reference(Image.open(io.BytesIO(download(obj["primaryImage"]))),isolate=True)
                return ref,extract_paths(ref),{"title":obj["title"],"id":"met:36043","url":obj.get("objectURL"),
                                               "credit":"The Metropolitan Museum of Art • Open Access / CC0"}
        except (OSError, ValueError, KeyError, cv2.error):
            pass
    queries = list(QUERIES)
    rng.shuffle(queries)
    errors = []
    for query in queries[:6]:
        try:
            search = API + "v1.1/search?" + urllib.parse.urlencode(
                {"hasImages":"true", "q":query, "title":"true", "limit":100})
            ids = get_json(search).get("objectIDs") or []
        except (OSError, ValueError) as exc:
            errors.append(str(exc)); continue
        rng.shuffle(ids)
        for oid in ids[:24]:
            if f"met:{oid}" in used:
                continue
            try:
                obj = get_json(API + f"v1/objects/{oid}")
                title = obj.get("title", "").strip()
                if not obj.get("isPublicDomain") or not title or title.casefold() in used or BAD_TITLE.search(title) or len(title)>75:
                    continue
                words = re.findall(r"[a-zA-Z]+",title.lower())
                # Prefer a single named creature/plant, not a scene containing one.
                if not words or len(words)>5 or not any(w in (query,query+"s",query+"es") for w in words[:3]):
                    continue
                # Only a subject name or a short subject description.
                if any(w in {"and","with","in","on","at","of","for","from","by"} for w in words):
                    continue
                if " ".join(w for w in words if w not in {"a","an","the"}) in used:
                    continue
                medium = (obj.get("medium") or "").lower()
                if not any(m in medium for m in ("watercolor","watercolour","colored","coloured","color","colour","gouache","painting","pastel")):
                    continue
                url = obj.get("primaryImageSmall") or obj.get("primaryImage")
                if not url or urllib.parse.urlparse(url).hostname != "images.metmuseum.org":
                    continue
                ref = fit_reference(Image.open(io.BytesIO(download(url))), isolate=True)
                rgb = np.asarray(ref).astype(np.int16)
                if np.mean((rgb.max(axis=2)-rgb.min(axis=2))>35)<.02:
                    continue
                paths = extract_paths(ref)
                return ref, paths, {"title":title, "id":f"met:{oid}", "url":obj.get("objectURL"),
                                     "credit":"The Metropolitan Museum of Art • Open Access / CC0"}
            except (OSError, ValueError, KeyError, cv2.error) as exc:
                errors.append(str(exc))
            finally:
                time.sleep(.12)
    raise RuntimeError("No unused detailed public-domain reference found; no low-quality fallback. " + "; ".join(errors[-3:]))


def render(ref, paths, meta, output="video.mp4", preview=False):
    w, h = ref.size
    origin = ((W-w)//2, (H-h)//2)
    x, y = origin
    box = (x, y, x+w, y+h)
    font = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n)
    base = Image.new("RGB", (W,H), PAPER)
    d = ImageDraw.Draw(base)
    title = meta["title"]
    while len(title)>65:
        title = title[:62].rsplit(" ",1)[0]+"…"
    size = 56
    while d.textlength(title,font=font(size))>W-100 and size>24:
        size -= 2
    d.text((W//2, 215), title, font=font(size), fill="#272d29", anchor="mm")
    d.text((W//2, H-105), meta["credit"], font=font(24), fill="#64665e", anchor="mm")
    # White-paper reference margins are softly blended into the page.
    color = np.asarray(ref, dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    fade = np.clip(np.minimum.reduce([xx, yy, w-1-xx, h-1-yy])/12,0,1)[...,None]
    color = (color*fade + np.array(PAPER)*(1-fade)).astype(np.uint8)
    ink = np.full((h,w,3), PAPER, dtype=np.uint8)
    offsets = np.cumsum([0]+[len(p) for p in paths])
    n_total = int(offsets[-1])
    ix = previous = 0
    proc = None
    if not preview:
        proc = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
            "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264",
            "-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",output],
            stdin=subprocess.PIPE)
    try:
        for frame in range(480):
            t = frame/FPS
            target = min(n_total, int(t/7.5*n_total))
            pen = None
            while ix < len(paths) and previous < target:
                p = paths[ix]
                start = max(0, previous-int(offsets[ix])-1)
                end = min(len(p), target-int(offsets[ix]))
                if end-start >= 2:
                    cv2.polylines(ink, [p[start:end]], False, (45,49,46), 2 if len(p)>320 else 1, cv2.LINE_AA)
                if end:
                    pen = p[end-1]
                previous = int(offsets[ix])+end
                if end == len(p):
                    ix += 1
            if preview and frame not in (150,225,300,390,479):
                continue
            page = base.copy()
            if t < 7.5:
                page.paste(Image.fromarray(ink), origin)
                if pen is not None:
                    px, py = int(pen[0])+x, int(pen[1])+y
                    pencil = ImageDraw.Draw(page)
                    pencil.line((px,py,px+46,py-80),fill="#8a653e",width=8)
                    pencil.line((px,py,px+7,py-12),fill="#343631",width=3)
            elif t < 10:
                # Only after the last detail line; reveal exact reference colours
                # with an organic diagonal wash, rather than filling stock shapes.
                p = (t-7.5)/2.5
                ramp = (xx/max(1,w-1)*.38 + yy/max(1,h-1)*.62)
                a = np.clip((p*1.25-ramp)/.25,0,1)[...,None]
                mixed = (ink*(1-a)+color*a).astype(np.uint8)
                page.paste(Image.fromarray(mixed), origin)
            else:
                # Preserve the actual source, with a restrained camera move.
                shift = round(8*math.sin((t-10)*1.1))
                page.paste(Image.fromarray(color), (x,y+shift))
            if preview:
                page.save(f"preview-{frame:03d}.jpg",quality=95)
            else:
                proc.stdin.write(page.tobytes())
        if proc:
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("ffmpeg failed")
    finally:
        if proc and proc.poll() is None:
            proc.kill()
            proc.wait()
    Image.fromarray(ink).save("outline.png")
    ref.save("reference.png")
    Path("selected_topic.txt").write_text(meta["title"])
    Path("selected_svg.txt").write_text(meta["id"])
    Path("caption.txt").write_text(f"{meta['title']} — drawn from its actual reference. {meta['credit']} {meta.get('url') or ''} #Drawing #Art #Animation")
    Path("reference_source.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    print(f"{len(paths)} continuous strokes, {n_total} source edge pixels; {meta['id']}",flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference",type=Path,help="Optional local original or licensed image")
    parser.add_argument("--met-id",type=int,help="Preview a specific Met Open Access object")
    parser.add_argument("--title",default="Reference drawing")
    parser.add_argument("--seed",type=int,default=int(os.environ.get("GITHUB_RUN_ID","1")))
    parser.add_argument("--preview",action="store_true",help="Save five stills instead of MP4")
    args = parser.parse_args()
    if args.reference:
        ref = fit_reference(Image.open(args.reference))
        paths = extract_paths(ref)
        meta = {"title":args.title,"id":"local:"+args.reference.name,"credit":"Provided reference","url":""}
    elif args.met_id:
        obj = get_json(API+f"v1/objects/{args.met_id}")
        if not obj.get("isPublicDomain") or not obj.get("primaryImage"):
            raise ValueError("Not a public-domain reference")
        ref = fit_reference(Image.open(io.BytesIO(download(obj["primaryImage"]))),isolate=True)
        paths = extract_paths(ref)
        meta = {"title":obj["title"],"id":f"met:{args.met_id}","credit":"The Metropolitan Museum of Art • Open Access / CC0","url":obj.get("objectURL")}
    else:
        history = Path("world_history.json")
        used = json.loads(history.read_text()) if history.exists() else []
        ref,paths,meta = choose_reference(used,args.seed)
    render(ref,paths,meta,preview=args.preview)


if __name__ == "__main__":
    main()
