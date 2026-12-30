"""Extensible procedural scenes; not an unrestricted AI generator."""
import math, random, argparse, subprocess
from PIL import Image, ImageDraw, ImageFont
P=argparse.ArgumentParser()
P.add_argument("--seed",type=int,required=True)
P.add_argument("--output",default="video.mp4")
a=P.parse_args()
r=random.Random(a.seed)
palette=["#e9a34c","#e17b72","#79b8cf","#9ab96e","#ac91d1"]
def oval(x,y,w,h):
    return [(x+w*math.cos(i*math.tau/100),y+h*math.sin(i*math.tau/100)) for i in range(101)]
def poly(*p): return list(p)+[p[0]]
def part(c,p): return (c,p)
c=r.choice(palette)
def fish():
    return [part(c,oval(330,650,145,85)),part(c,poly((455,650),(560,565),(560,735))),part("#fff",oval(245,625,20,20)),part("#243744",oval(239,625,8,8)),part("#e7bc70",poly((335,650),(390,700),(310,705)))]
def balloon():
    return [part(c,oval(360,570,120,150)),part(c,poly((360,715),(343,743),(377,743))),part("#876a58",[(360,743),(350,780),(365,820),(350,870)])]
def car():
    return [part(c,poly((150,690),(190,610),(300,610),(355,535),(465,535),(535,610),(580,630),(580,735),(150,735))),part("#bfe2ec",poly((320,610),(365,550),(450,550),(505,610))),part("#35434a",oval(250,735,52,52)),part("#35434a",oval(480,735,52,52)),part("#aabac1",oval(250,735,22,22)),part("#aabac1",oval(480,735,22,22))]
def planet():
    return [part(c,oval(360,650,145,145)),part("#eac78a",oval(360,650,245,35))]
def leaf():
    return [part("#79b66b",[(360+145*math.sin(i*math.pi/100)*math.cos(i*math.pi/100),470+340*i/100) for i in range(101)]+[(360-145*math.sin(i*math.pi/100),470+340*i/100) for i in reversed(range(101))])]
def kite():
    return [part(c,poly((360,450),(510,610),(360,790),(210,610))),part("#876a58",[(360,790),(345,825),(380,865),(350,910)])]
catalog=[("Fish",fish,"swim"),("Balloon",balloon,"rise"),("Car",car,"drive"),("Ringed planet",planet,"orbit"),("Leaf",leaf,"fall"),("Kite",kite,"fly")]
name,build,motion=catalog[a.seed%len(catalog)]
parts=build()
font=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",n)
proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r","30","-i","-","-c:v","libx264","-pix_fmt","yuv420p","-preset","veryfast",a.output],stdin=subprocess.PIPE)
for i in range(450):
    t=i/30; m=max(0,t-10); dx=dy=0
    if motion=="swim": dx=-150*m; dy=8*math.sin(m*4)
    elif motion=="drive": dx=150*m
    elif motion=="rise": dy=-180*m; dx=12*math.sin(m*3)
    elif motion=="fall": dy=145*m; dx=25*math.sin(m*3)
    elif motion=="fly": dy=-130*m; dx=35*m
    elif motion=="orbit": dx=65*math.sin(m); dy=30*(1-math.cos(m))
    im=Image.new("RGB",(720,1280),"#fff9ee"); d=ImageDraw.Draw(im)
    d.text((360,170),name,font=font(54),fill="#354d43",anchor="mm")
    progress=min(len(parts),t/7*len(parts)); color=min(1,max(0,(t-7)/3))
    for j,(col,pts) in enumerate(parts):
        pts=[(x+dx,y+dy) for x,y in pts]
        k=max(0,min(1,progress-j))
        if k>=1:
            rgb=tuple(int(col[n:n+2],16) for n in (1,3,5))
            fill=tuple(round(255*(1-color)+v*color) for v in rgb)
            if len(pts)>4 and pts[0]!=pts[-1] and j==1 and motion in ("rise","fly"):
                d.line(pts,fill="#46564e",width=4)
            else:
                d.polygon(pts,fill=fill); d.line(pts,fill="#46564e",width=3)
        elif k>0:
            n=max(2,int(k*len(pts))); d.line(pts[:n],fill="#46564e",width=3)
            x,y=pts[n-1]; d.line((x,y,x+65,y-95),fill="#46564e",width=10)
    d.text((360,1100),"Watch it move!" if m else ("Adding colour..." if t>=7 else "Drawing..."),font=font(30),fill="#354d43",anchor="mm")
    proc.stdin.write(im.tobytes())
proc.stdin.close()
if proc.wait(): raise SystemExit("Render failed")
with open("caption.txt","w") as f: f.write(f"Learn about {name}! #Drawing #Education #Animation")
