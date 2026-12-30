import json, re, urllib.request, io, math, subprocess
from pathlib import Path
import cairosvg
from PIL import Image, ImageDraw, ImageFont
BASE="https://raw.githubusercontent.com/hfg-gmuend/openmoji/master/"
def get(path):
    with urllib.request.urlopen(BASE+path,timeout=30) as r:
        return r.read()
def choose(used):
    used={x.casefold() for x in used}
    for item in json.loads(get("data/openmoji.json")):
        name=item["annotation"]
        code=item["hexcode"]
        if item["group"] not in {"animals-nature","food-drink","travel-places","objects"}: continue
        if item.get("skintone") or not re.fullmatch(r"[0-9A-F-]+",code): continue
        if name.casefold() in used or ("svg:"+code).casefold() in used: continue
        if any(w in name.casefold() for w in ["gun","weapon","knife","bomb","cigarette","beer","wine","cocktail","coffin","syringe","pill"]): continue
        try:
            black=get("black/svg/"+code+".svg")
            color=get("color/svg/"+code+".svg")
            return name,code,black,color
        except OSError:
            continue
    raise SystemExit("Online catalog exhausted")
def render(used):
    name,code,black,color=choose(used)
    def raster(svg):
        return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg,output_width=480,output_height=480))).convert("RGBA")
    outline,filled=raster(black),raster(color)
    font=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",n)
    title,small=font(44),font(24)
    proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r","30","-i","-","-c:v","libx264","-pix_fmt","yuv420p","-preset","veryfast","video.mp4"],stdin=subprocess.PIPE)
    for i in range(480):
        t=i/30
        im=Image.new("RGB",(720,1280),"#faf8ef")
        d=ImageDraw.Draw(im)
        d.text((360,170),name.title(),font=title,fill="#354d43",anchor="mm")
        if t<7.5:
            h=max(1,int(480*t/7.5))
            art=outline.crop((0,0,480,h))
            im.paste(art,(120,400),art)
        else:
            art=Image.blend(outline,filled,min(1,(t-7.5)/2.5))
            m=max(0,t-10)
            dy=int(8*math.sin(m*2))
            im.paste(art,(120,400+dy),art)
        d.text((360,1050),"Discover something new!",font=small,fill="#58776a",anchor="mm")
        d.text((360,1170),"OpenMoji • adapted • CC BY-SA 4.0",font=small,fill="#58776a",anchor="mm")
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait(): raise SystemExit("Render failed")
    Path("selected_topic.txt").write_text(name)
    Path("selected_svg.txt").write_text("svg:"+code)
    Path("caption.txt").write_text(f"Discover {name}! Artwork: OpenMoji (https://openmoji.org), adapted animation, CC BY-SA 4.0 https://creativecommons.org/licenses/by-sa/4.0/ #Education #Drawing")
if __name__=="__main__":
    p=Path("world_history.json")
    render(set(json.loads(p.read_text())) if p.exists() else set())
