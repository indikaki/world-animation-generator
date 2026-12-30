import argparse, math, subprocess
from PIL import Image, ImageDraw, ImageFont
p=argparse.ArgumentParser()
p.add_argument("--topic", choices=["flower","rocket","rain"], required=True)
a=p.parse_args()
W,H=720,1280
font=lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",n)
def ellipse(cx,cy,rx,ry):
    return [(cx+rx*math.cos(i*math.tau/100),cy+ry*math.sin(i*math.tau/100)) for i in range(101)]
def shapes(t):
    if a.topic=="flower":
        sway=12*math.sin(t*2)
        x=360+sway
        s=[("#408c51",[(345,970),(x-9,660),(x+9,660),(375,970),(345,970)]),("#70b75e",[(360,850),(245,780),(210,790),(250,850),(360,850)]),("#70b75e",[(360,900),(480,810),(510,820),(470,890),(360,900)])]
        for i in range(12):
            angle=i*math.tau/12
            s.append(("#f5bf39",ellipse(x+95*math.cos(angle),590+95*math.sin(angle),44,48)))
        return s+[("#92562d",ellipse(x,590,65,65))]
    if a.topic=="rocket":
        y=700-170*t
        return [("#e75a50",[(310,y+70),(255,y+155),(310,y+130),(310,y+70)]),("#e75a50",[(410,y+70),(465,y+155),(410,y+130),(410,y+70)]),("#e6edf5",[(310,y+140),(310,y-65),(360,y-155),(410,y-65),(410,y+140),(310,y+140)]),("#60b9e0",ellipse(360,y-20,28,28)),("#e75a50",[(310,y-65),(360,y-155),(410,y-65),(310,y-65)])]
    return [("#aabed0",ellipse(260,570,100,65)),("#aabed0",ellipse(360,520,105,95)),("#aabed0",ellipse(460,570,100,65)),("#aabed0",[(260,570),(460,570),(460,635),(260,635),(260,570)])]
proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r","30","-i","-","-c:v","libx264","-pix_fmt","yuv420p","-preset","veryfast","video.mp4"],stdin=subprocess.PIPE)
for i in range(450):
    t=i/30
    motion=max(0,t-10)
    im=Image.new("RGB",(W,H),"#fff9ee")
    d=ImageDraw.Draw(im)
    d.text((360,130),"DRAW & BRING TO LIFE",font=font(26),fill="#526e63",anchor="mm")
    d.text((360,210),a.topic.title(),font=font(60),fill="#354d43",anchor="mm")
    ss=shapes(motion)
    progress=min(len(ss),t/7*len(ss))
    color=min(1,max(0,(t-7)/3))
    for j,(hexcol,pts) in enumerate(ss):
        k=max(0,min(1,progress-j))
        if k>=1:
            rgb=tuple(int(hexcol[n:n+2],16) for n in (1,3,5))
            fill=tuple(round(255*(1-color)+v*color) for v in rgb)
            d.polygon(pts,fill=fill)
            d.line(pts,fill="#46564e",width=3)
        elif k>0:
            n=max(2,int(k*len(pts)))
            d.line(pts[:n],fill="#46564e",width=3)
            x,y=pts[n-1]
            d.line((x,y,x+65,y-95),fill="#46564e",width=12)
    if motion and a.topic=="rain":
        for j in range(15):
            x=210+(j*67)%300
            y=650+(motion*260+j*71)%340
            d.line((x,y,x-8,y+19),fill="#509fd5",width=5)
    if motion and a.topic=="rocket":
        y=700-170*motion
        d.polygon([(335,y+140),(385,y+140),(360,y+210+12*math.sin(t*30))],fill="#ffac38")
    d.text((360,1100),"Watch it move!" if motion else ("Adding colour..." if t>=7 else "Drawing..."),font=font(30),fill="#354d43",anchor="mm")
    proc.stdin.write(im.tobytes())
proc.stdin.close()
if proc.wait(): raise SystemExit("FFmpeg failed")
