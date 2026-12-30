import math, subprocess, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H,FPS,FRAMES=720,1280,30,450
BG=(250,248,239)
SEED=int(os.environ.get('FLOWER_SEED','0'))
RNG=random.Random(SEED)
PETAL=RNG.choice([(238,151,177),(248,183,103),(171,155,235),(244,139,117),(249,211,99)]) if SEED else (238,151,177)
PETALS=RNG.choice([7,8,9,10,11]) if SEED else 10
SCALE=RNG.uniform(1.55,1.95) if SEED else 1.7
def cubic(p0,p1,p2,p3,n=180):
    t=np.linspace(0,1,n)[:,None]
    return (1-t)**3*np.array(p0)+3*(1-t)**2*t*np.array(p1)+3*(1-t)*t*t*np.array(p2)+t**3*np.array(p3)
def smooth_path(points):
    # Arc-length resampling makes the drawing pen advance at a steady speed.
    d=np.sqrt(((np.diff(points,axis=0))**2).sum(axis=1))
    s=np.r_[0,np.cumsum(d)]
    u=np.linspace(0,s[-1],max(2,int(s[-1]/2)))
    return np.column_stack([np.interp(u,s,points[:,k]) for k in range(2)])
def curve(a,b,c,d): return smooth_path(cubic(a,b,c,d))
def closed_petal(cx,cy,angle,scale=1):
    # Bezier teardrop, rotated around the flower centre.
    local=curve((0,0),(-30,-30),(-27,-83),(0,-94))
    other=curve((0,-94),(27,-83),(30,-30),(0,0))
    pts=np.vstack([local,other[1:]])
    co,si=math.cos(angle),math.sin(angle)
    rot=np.array([[co,-si],[si,co]])
    return pts@rot.T*scale+np.array([cx,cy])
def make_paths():
    cx,cy=360,570
    paths=[]
    # stem and two leaves are drawn before the blossom.
    stem=curve((360,570),(350,740),(375,850),(360,965))
    paths.append((stem,(48,112,67),False))
    leaf1=np.vstack([curve((360,810),(300,755),(235,755),(220,800)),curve((220,800),(260,835),(315,840),(360,810))[1:]])
    leaf2=np.vstack([curve((365,870),(425,810),(490,820),(505,860)),curve((505,860),(460,900),(405,900),(365,870))[1:]])
    paths += [(leaf1,(73,151,83),True),(leaf2,(73,151,83),True)]
    for i in range(PETALS):
        paths.append((closed_petal(cx,cy,i*math.tau/PETALS,SCALE),PETAL,True))
    # central disc as a smooth circular outline
    theta=np.linspace(0,math.tau,260)
    centre=np.column_stack([cx+42*np.cos(theta),cy+42*np.sin(theta)])
    paths.append((centre,(245,190,75),True))
    return paths
PATHS=make_paths()
def gradient_color(base, x, y, shade):
    # Warm highlight near top-left and gentle edge shading.
    light=max(0,min(1,0.18-(y%1280)/9000-(x%720)/18000))
    return tuple(int(max(0,min(255,v*(0.88+light+0.10*shade)))) for v in base)
def draw_frame(t):
    im=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(im)
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",28)
    title=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",54)
    d.text((360,115),"DRAW & BRING TO LIFE",font=font,fill=(83,117,98),anchor="mm")
    d.text((360,190),"A Little Flower",font=title,fill=(54,77,67),anchor="mm")
    d.rounded_rectangle((45,280,675,1040),radius=34,fill=(246,246,235))
    if t>=8: d.ellipse((235,950,485,985),fill=(226,233,212))
    total=sum(len(p) for p,_,_ in PATHS)
    drawing_end=8.0
    coloring_start=8.0
    coloring_end=10.0
    progress=min(1,t/drawing_end)
    reveal=progress*total
    offset=0
    # Gentle wind sway only after the drawing is complete; no reverse playback.
    wind=max(0,t-10)
    sway=13*math.sin(wind*1.7)*min(1,wind)
    for idx,(pts,base,fill) in enumerate(PATHS):
        n=len(pts); visible=max(0,min(n,int(reveal-offset)))
        if visible>1:
            shown=pts[:visible].copy()
            if t>=10:
                weight=np.clip((965-shown[:,1])/395,0,1)
                shown[:,0]+=sway*weight
            col=base
            if t>=coloring_start:
                amount=min(1,(t-coloring_start)/(coloring_end-coloring_start))
                col=tuple(int(255*(1-amount)+v*amount) for v in base)
            # Smooth round-capped stroke gives a continuous pen trace.
            xy=[tuple(map(float,p)) for p in shown]
            d.line(xy,fill=col,width=12 if idx==0 else 4,joint="curve")
            if visible==n and t>=coloring_start and fill:
                poly=pts.copy()
                if t>=10:
                    poly[:,0]+=sway*np.clip((965-poly[:,1])/395,0,1)
                colfill=tuple(int(255*(1-min(1,(t-8)/2))+v*min(1,(t-8)/2)) for v in base)
                xy2=[tuple(map(float,p)) for p in poly]
                x0=max(0,int(poly[:,0].min())); x1=min(W,int(poly[:,0].max())+2)
                y0=max(0,int(poly[:,1].min())); y1=min(H,int(poly[:,1].max())+2)
                if x1>x0 and y1>y0:
                    mask=Image.new("L",(x1-x0,y1-y0))
                    ImageDraw.Draw(mask).polygon([(x-x0,y-y0) for x,y in xy2],fill=255)
                    yy,xx=np.mgrid[0:y1-y0,0:x1-x0]
                    light=np.clip(1.15-0.35*(yy/max(1,y1-y0)+xx/max(1,x1-x0))/2,0,1.2)
                    rgb=np.clip(np.array(colfill)[None,None,:]*light[:,:,None],0,255).astype(np.uint8)
                    im.paste(Image.fromarray(rgb),(x0,y0),mask)
                d.line([tuple(map(float,p)) for p in poly],fill=tuple(max(0,v-35) for v in colfill),width=3,joint="curve")
        offset+=n
    if t<8: label="Drawing each curve..."
    elif t<10: label="Adding soft colours..."
    else: label="A flower moving in the breeze"
    d.text((360,1100),label,font=font,fill=(65,91,76),anchor="mm")
    return im
def main():
    cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart","flower_v11.mp4"]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(FRAMES):
            proc.stdin.write(np.asarray(draw_frame(i/FPS),dtype=np.uint8).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait()!=0: raise SystemExit("FFmpeg render failed")
    with open("flower_caption.txt","w") as f:
        f.write("A little flower, drawn one smooth curve at a time 🌸 #Drawing #Art #Animation #Learn")
if __name__=="__main__": main()
