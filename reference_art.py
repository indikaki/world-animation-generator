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
                if tutorial_plan(ref,paths)[-1]["end"]+21>360:
                    continue  # choose a less dense reference rather than speed up its tutorial
                return ref, paths, {"title":title, "id":f"met:{oid}", "url":obj.get("objectURL"),
                                     "credit":"The Metropolitan Museum of Art • Open Access / CC0"}
            except (OSError, ValueError, KeyError, cv2.error) as exc:
                errors.append(str(exc))
            finally:
                time.sleep(.12)
    raise RuntimeError("No unused detailed public-domain reference found; no low-quality fallback. " + "; ".join(errors[-3:]))


def tutorial_plan(ref, paths):
    """Trace recognizable silhouette first, then regional primary/fine lines.
    Every path retains the reference's actual pixels."""
    w,h = ref.size
    rgb = np.asarray(ref,dtype=np.int16)
    mask = (np.max(np.abs(rgb-np.array(PAPER)),axis=2)>27).astype(np.uint8)*255
    # Only close tiny gaps in the true foreground mask, never invent geometry.
    mask = cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    contours,_ = cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)
    outlines = []
    for c in sorted(contours,key=cv2.contourArea,reverse=True):
        if cv2.contourArea(c)<w*h*.004:
            continue
        p=c[:,0,:].astype(np.int32)
        if len(p)>20:
            # Start at top left and return to the same endpoint.
            start=int(np.argmin(p[:,1]+p[:,0]*.08))
            p=np.roll(p,-start,axis=0)
            outlines.append(np.concatenate([p,p[:1]]))
    if not outlines:
        outlines=[max(paths,key=len)]
    # No double drawing around the silhouette. Paths touching the boundary
    # are retained only if they contain meaningful internal segments.
    boundary=np.zeros((h,w),np.uint8)
    for p in outlines:
        cv2.polylines(boundary,[p],False,255,5)
    regional=[[],[],[]]
    for p in paths:
        near = boundary[p[:,1],p[:,0]]>0
        # Split into interior runs, preserving the untouched source points.
        changes=np.flatnonzero(np.diff(np.r_[False,~near,False])) 
        for a,b in zip(changes[::2],changes[1::2]):
            q=p[a:b]
            if len(q)<4: continue
            # Assign by the path's median location; keep a connected stroke whole.
            region=min(2,int(np.median(q[:,1])*3/h))
            regional[region].append(q)
    def order_region(items):
        # Establish long structural lines first, then draw nearby fine details
        # in a consistent reading direction rather than jumping at random.
        big=[p for p in items if len(p)>=75]
        fine=[p for p in items if len(p)<75]
        key=lambda p:(int(np.median(p[:,1])//65),int(np.median(p[:,0])//65),-len(p))
        return sorted(big,key=key)+sorted(fine,key=key)
    stages=[("Draw the outer outline",outlines,True)]
    for title,items in zip(("Draw the upper details","Draw the middle details","Draw the lower details"),regional):
        if items: stages.append((title,order_region(items),False))
    plan=[]
    clock=0.
    for title,items,outer in stages:
        durations=[]
        for q in items:
            length=float(np.linalg.norm(np.diff(q,axis=0),axis=1).sum())
            # Main lines move slowly, while short texture lines have their
            # own minimum visible stroke time.
            speed=145 if outer else 260 if len(q)>=75 else 800
            durations.append(max(.075,length/speed))
        draw=max(10.,sum(durations))
        durations=np.array(durations,dtype=float)*draw/sum(durations)
        plan.append({"label":title,"paths":items,"timing":np.r_[0.,np.cumsum(durations)],
                     "start":clock,"draw_end":clock+draw,"end":clock+draw+3.5})
        clock+=draw+3.5
    return plan


def render(ref, paths, meta, output="video.mp4", preview=False):
    w,h=ref.size
    x,y=(W-w)//2,(H-h)//2
    font=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",n)
    plan=tutorial_plan(ref,paths)
    if meta.get("id")=="met:36043" and len(plan)==4:
        for stage,label in zip(plan,("Draw the bird's outer outline","Draw the head and upper feathers",
                                     "Draw the body and wing feathers","Draw the tail and feet")):
            stage["label"]=label
    color_start=plan[-1]["end"]
    color_end=color_start+14.0
    duration=color_end+7.0
    if duration>360:
        raise ValueError("Reference is too intricate for a readable six-minute tutorial")
    # Render static/slow-motion frames at 15 Hz; encoded output is still 30 FPS.
    # This keeps CPU cost manageable for 90–180 second tutorials.
    render_fps=15
    frames=int(math.ceil(duration*render_fps))
    stage_count=len(plan)+1
    title=meta["title"]
    if len(title)>64: title=title[:61].rsplit(" ",1)[0]+"…"
    size=58
    while font(size).getlength(title)>W-100 and size>24:size-=2
    def header(label, step, paused=False):
        base=Image.new("RGB",(W,H),PAPER)
        d=ImageDraw.Draw(base)
        d.text((W//2,180),title,font=font(size),fill="#272d29",anchor="mm")
        d.text((W//2,300),f"STEP {step} OF {stage_count}",font=font(36),fill="#64756a",anchor="mm")
        label_size=48
        while font(label_size).getlength(label)>W-90 and label_size>28:label_size-=2
        d.text((W//2,370),label,font=font(label_size),fill="#272d29",anchor="mm")
        if paused:
            d.text((W//2,1580),"Pause and copy this step",font=font(39),fill="#63766a",anchor="mm")
        d.text((W//2,H-105),meta["credit"],font=font(24),fill="#64665e",anchor="mm")
        return base
    headers=[]
    for i,s in enumerate(plan,1):
        headers.append((header(s["label"],i),header(s["label"],i,True)))
    color_header=header("Add the original colours",stage_count)
    final_header=header("Finished — take a closer look",stage_count)
    color=np.asarray(ref,dtype=np.float32)
    yy,xx=np.mgrid[0:h,0:w]
    fade=np.clip(np.minimum.reduce([xx,yy,w-1-xx,h-1-yy])/12,0,1)[...,None]
    color=(color*fade+np.array(PAPER)*(1-fade)).astype(np.uint8)
    ramp=(xx/max(1,w-1)*.38+yy/max(1,h-1)*.62)
    ink=np.full((h,w,3),PAPER,dtype=np.uint8)
    stage_ix=0
    path_ix=0
    previous=0
    def draw_until(stage, elapsed):
        nonlocal path_ix,previous
        timing=stage["timing"]
        items=stage["paths"]
        pen=None
        while path_ix<len(items):
            p=items[path_ix]
            fraction=np.clip((elapsed-timing[path_ix])/(timing[path_ix+1]-timing[path_ix]),0,1)
            target=min(len(p),max(0,int(fraction*len(p))))
            if target>previous:
                begin=max(0,previous-1)
                if target-begin>=2:
                    width=2 if stage_ix==0 or len(p)>=75 else 1
                    cv2.polylines(ink,[p[begin:target]],False,(45,49,46),width,cv2.LINE_AA)
                previous=target
                pen=p[target-1]
            if target<len(p):break
            path_ix+=1
            previous=0
        return pen
    preview_frames={min(frames-1,int((s["draw_end"]+1)*render_fps)) for s in plan}
    preview_frames|={frames-1,int((color_start+7)*render_fps)}
    proc=None
    if not preview:
        proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
            "-s",f"{W}x{H}","-r",str(render_fps),"-i","-","-an","-vf","fps=30",
            "-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",
            "-threads","4","-movflags","+faststart",output],stdin=subprocess.PIPE)
    try:
        for frame in range(frames):
            t=frame/render_fps
            while stage_ix<len(plan) and t>=plan[stage_ix]["end"]:
                draw_until(plan[stage_ix],float("inf"))
                stage_ix+=1
                path_ix=previous=0
            if stage_ix<len(plan):
                s=plan[stage_ix]
                paused=t>=s["draw_end"]
                pen=draw_until(s,t-s["start"])
                if preview and frame not in preview_frames:continue
                page=headers[stage_ix][int(paused)].copy()
                page.paste(Image.fromarray(ink),(x,y))
                if not paused and pen is not None:
                    px,py=int(pen[0])+x,int(pen[1])+y
                    d=ImageDraw.Draw(page)
                    d.line((px,py,px+52,py-86),fill="#9b7144",width=9)
                    d.line((px,py,px+8,py-13),fill="#343631",width=3)
                progress=np.clip((t-s["start"])/(s["draw_end"]-s["start"]),0,1)
            elif t<color_end:
                if preview and frame not in preview_frames:continue
                page=color_header.copy()
                progress=np.clip((t-color_start)/(color_end-color_start),0,1)
                a=np.clip((progress*1.25-ramp)/.25,0,1)[...,None]
                page.paste(Image.fromarray((ink*(1-a)+color*a).astype(np.uint8)),(x,y))
            else:
                if preview and frame not in preview_frames:continue
                page=final_header.copy()
                page.paste(Image.fromarray(color),(x,y))
                progress=1.
            d=ImageDraw.Draw(page)
            d.rounded_rectangle((150,1680,930,1695),radius=7,fill="#e4e1d7")
            if progress>0:
                d.rounded_rectangle((150,1680,150+int(780*progress),1695),radius=7,fill="#63766a")
            if preview:page.save(f"tutorial-step-{frame:05d}.jpg",quality=95)
            else:proc.stdin.write(page.tobytes())
        if proc:
            proc.stdin.close()
            if proc.wait():raise RuntimeError("ffmpeg failed")
    finally:
        if proc and proc.poll() is None:
            proc.kill()
            proc.wait()
    Image.fromarray(ink).save("outline.png")
    ref.save("reference.png")
    Path("selected_topic.txt").write_text(meta["title"])
    Path("selected_svg.txt").write_text(meta["id"])
    Path("caption.txt").write_text(f"{meta['title']} — step-by-step drawing tutorial. {meta['credit']} {meta.get('url') or ''} #Drawing #Art #LearnToDraw")
    Path("reference_source.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    timeline={"duration":frames/render_fps,"stages":[{k:s[k] for k in ("label","start","draw_end","end")} for s in plan],
              "color_start":color_start,"color_end":color_end,"final_hold":7.0}
    Path("tutorial_timeline.json").write_text(json.dumps(timeline,indent=2))
    print(f"{len(plan)} drawing steps, {len(paths)} source strokes, {duration:.1f}s tutorial; {meta['id']}",flush=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference",type=Path,help="Optional local original or licensed image")
    parser.add_argument("--met-id",type=int,help="Preview a specific Met Open Access object")
    parser.add_argument("--title",default="Reference drawing")
    parser.add_argument("--seed",type=int,default=int(os.environ.get("GITHUB_RUN_ID","1")))
    parser.add_argument("--preview",action="store_true",help="Save stage-end stills instead of MP4")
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
