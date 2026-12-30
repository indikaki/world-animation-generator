import math, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
def oval(x,y,a,b):
    t=np.linspace(0,2*math.pi,240)
    return np.column_stack((x+a*np.cos(t),y+b*np.sin(t)))
def shape(*points):
    p=np.array(points,float)
    out=[]
    for i in range(len(p)):
        a,b,c,d=[p[j%len(p)] for j in (i-1,i,i+1,i+2)]
        t=np.linspace(0,1,50)[:,None]
        out.extend(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    return np.vstack([out,out[0]])
def part(color,points): return color,points
def fruit(color,kind):
    body=shape((360,480),(475,465),(520,570),(480,735),(360,780),(240,735),(200,570),(245,465))
    if kind=="Pear": body=shape((360,420),(410,470),(430,550),(505,680),(460,770),(260,770),(215,680),(290,550),(310,470))
    return [part("#79533b",shape((350,500),(345,430),(370,390),(380,400),(365,500))),part("#65a66c",shape((365,440),(430,385),(490,400),(445,445))),part(color,body)]
def fish():
    return [part("#e99b65",shape((445,620),(565,530),(545,620),(565,710))),part("#f5b65d",oval(335,620,150,95)),part("#fff8ed",oval(245,595,26,30)),part("#35434a",oval(239,595,11,14)),part("#df825e",shape((320,620),(390,640),(340,690)))]
def balloon():
    return [part("#8b7568",shape((358,735),(365,735),(350,810),(370,885),(355,900),(345,810))),part("#b391df",oval(360,550,145,185)),part("#9673c4",shape((360,720),(340,755),(380,755)))]
def car():
    return [part("#e57875",shape((145,680),(185,600),(285,585),(345,505),(455,505),(530,590),(580,625),(580,725),(145,725))),part("#bce1e9",shape((315,585),(355,530),(445,530),(490,585))),part("#35434a",oval(245,725,53,53)),part("#35434a",oval(480,725,53,53)),part("#c5cbd0",oval(245,725,23,23)),part("#c5cbd0",oval(480,725,23,23))]
def planet():
    return [part("#d8b28b",oval(360,620,245,45)),part("#b49bdc",oval(360,590,140,140)),part("#e9c9a1",shape((120,620),(260,652),(460,652),(600,620),(460,680),(260,680)))]
def leaf():
    return [part("#75b87b",shape((360,420),(470,520),(485,660),(360,820),(235,660),(250,520)))]
def kite():
    return [part("#aa8bce",shape((360,410),(510,610),(360,790),(210,610))),part("#e9b86e",shape((360,410),(510,610),(360,620))),part("#9b7e65",shape((355,780),(365,780),(345,830),(380,880),(365,890),(335,830)))]
def mushroom():
    return [part("#e8d6ad",shape((310,610),(410,610),(425,800),(295,800))),part("#d97b70",shape((180,620),(220,490),(360,435),(500,490),(540,620),(360,655))),part("#fff2d7",oval(290,535,28,22)),part("#fff2d7",oval(420,520,33,25))]
def tree():
    return [part("#a77b57",shape((325,570),(395,570),(410,850),(310,850))),part("#75ad75",oval(280,530,125,120)),part("#83bd7d",oval(440,530,125,120)),part("#92c987",oval(360,440,140,145))]
def boat():
    return [part("#a67b58",shape((140,680),(580,680),(490,790),(230,790))),part("#8b6a53",shape((350,420),(365,420),(365,680),(350,680))),part("#e9b46c",shape((345,430),(345,650),(180,650))),part("#83b9d8",shape((375,450),(540,650),(375,650)))]
def rocket():
    return [part("#e99b65",shape((300,650),(230,780),(320,750))),part("#e99b65",shape((420,650),(490,780),(400,750))),part("#e4e9ef",shape((360,390),(445,530),(420,745),(300,745),(275,530))),part("#81bad6",oval(360,560,43,43))]
def cloud():
    return [part("#b5cde1",shape((180,650),(185,550),(260,520),(310,435),(420,440),(470,520),(540,550),(550,650),(360,690)))]
def sun():
    return [part("#f2c05c",shape(*[(360+(190 if i%2==0 else 145)*math.cos(i*math.pi/12),600+(190 if i%2==0 else 145)*math.sin(i*math.pi/12)) for i in range(24)])),part("#f8d97d",oval(360,600,120,120))]
CAT=[("Fish",fish,"swim"),("Apple",lambda:fruit("#df7773","Apple"),"still"),("Car",car,"drive"),("Mushroom",mushroom,"still"),("Balloon",balloon,"rise"),("Pear",lambda:fruit("#a8c56c","Pear"),"still"),("Sailboat",boat,"sail"),("Tree",tree,"sway"),("Ringed planet",planet,"orbit"),("Leaf",leaf,"fall"),("Kite",kite,"fly"),("Cloud",cloud,"drift"),("Sun",sun,"glow"),("Rocket",rocket,"rise")]
def render(index):
    name,build,motion=CAT[index]
    parts=[]
    for col,p in build():
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        u=np.linspace(0,s[-1],max(2,int(s[-1]/2)))
        parts.append((col,np.column_stack([np.interp(u,s,p[:,j]) for j in range(2)])))
    total=sum(len(p) for _,p in parts)
    font=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",n)
    title,small=font(52),font(29)
    proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r","30","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-preset","veryfast","video.mp4"],stdin=subprocess.PIPE)
    for i in range(480):
        t=i/30; m=max(0,t-10); dx=dy=0
        if motion=="swim": dx=-140*m;dy=10*math.sin(m*3)
        elif motion=="drive": dx=140*m
        elif motion=="rise": dy=-150*m
        elif motion=="sail": dx=95*m;dy=7*math.sin(m*3)
        elif motion=="fall": dy=min(300,70*m);dx=25*math.sin(m*2)
        elif motion=="fly": dy=-100*m;dx=40*m
        elif motion=="drift": dx=65*m
        elif motion=="orbit": dx=30*math.sin(m);dy=12*math.sin(m*2)
        im=Image.new("RGB",(720,1280),"#faf8ef");d=ImageDraw.Draw(im)
        d.text((360,145),"DRAW & DISCOVER",font=small,fill="#58776a",anchor="mm")
        d.text((360,220),name,font=title,fill="#354d43",anchor="mm")
        reveal=min(1,t/7.5)*total; offset=0; alpha=min(1,max(0,(t-7.5)/2.5))
        for col,p in parts:
            n=len(p); k=max(0,min(n,int(reveal-offset)));offset+=n
            if k<2: continue
            q=p.copy();q[:,0]+=dx;q[:,1]+=dy
            if motion=="sway": q[:,0]+=12*math.sin(m*2)*np.clip((850-q[:,1])/450,0,1)
            if motion in ("still","glow") and m:
                # Stationary objects receive moving light, not unrealistic locomotion.
                pass
            xy=[tuple(z) for z in q[:k]]
            if k==n and alpha>0:
                x0=max(0,int(q[:,0].min()));x1=min(720,int(q[:,0].max())+2)
                y0=max(0,int(q[:,1].min()));y1=min(1280,int(q[:,1].max())+2)
                if x1>x0 and y1>y0:
                    mask=Image.new("L",(x1-x0,y1-y0));ImageDraw.Draw(mask).polygon([(x-x0,y-y0) for x,y in xy],fill=255)
                    yy,xx=np.mgrid[0:y1-y0,0:x1-x0]
                    light=1.13-.28*(yy/max(1,y1-y0)+xx/max(1,x1-x0))/2
                    if motion in ("still","glow"): light+=.07*np.sin(m*2+xx/max(1,x1-x0)*4)
                    rgb=np.array([int(col[j:j+2],16) for j in (1,3,5)])
                    fill=np.clip((1-alpha)*250+alpha*rgb[None,None,:]*light[:,:,None],0,255).astype(np.uint8)
                    im.paste(Image.fromarray(fill),(x0,y0),mask)
            d.line(xy,fill="#46564e",width=4,joint="curve")
            if k<n:
                x,y=xy[-1];d.line((x,y,x+45,y-70),fill="#b58b65",width=9)
        d.text((360,1100),"Drawing..." if t<7.5 else "Adding colour..." if t<10 else "Look at the details!",font=small,fill="#58776a",anchor="mm")
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait(): raise SystemExit("Render failed")
    open("caption.txt","w").write(f"Discover {name}! #Drawing #Education #Animation")
if __name__=="__main__":
    render(int(sys.argv[1]))
