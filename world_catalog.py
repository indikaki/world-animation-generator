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
def berry():
    return [part("#d96c78",shape((360,790),(230,610),(245,490),(360,470),(475,490),(490,610))),part("#75aa69",shape((240,480),(320,450),(360,400),(400,450),(480,480),(360,520)))]
def orange():
    return [part("#efa34f",oval(360,620,150,150)),part("#78ae70",shape((360,475),(420,420),(490,435),(430,480)))]
def banana():
    return [part("#f4cf63",shape((210,450),(240,440),(285,590),(390,670),(510,630),(535,655),(440,755),(310,740),(230,630)))]
def butterfly():
    return [part("#b59bdf",shape((350,610),(220,440),(160,540),(230,660),(190,750),(300,770))),part("#e9a1bd",shape((370,610),(500,440),(560,540),(490,660),(530,750),(420,770))),part("#725b80",oval(360,620,25,135)),part("#725b80",oval(360,480,32,32))]
def turtle():
    return [part("#86b68b",oval(225,700,55,35)),part("#86b68b",oval(455,700,55,35)),part("#86b68b",oval(500,600,65,48)),part("#8fae67",oval(335,620,160,110)),part("#fff9ed",oval(520,585,13,13)),part("#34443d",oval(524,585,6,6))]
def ladybug():
    return [part("#35434a",oval(360,470,65,55)),part("#dc7775",oval(360,620,140,150))]+[part("#35434a",oval(x,y,22,24)) for x,y in [(300,550),(420,550),(285,650),(435,650),(360,710)]]
def jellyfish():
    return [part("#b6a0d9",shape((x-9,610),(x+9,610),(x+25,730),(x-10,830),(x-20,730))) for x in [260,310,360,410,460]]+[part("#e4b0d7",shape((190,620),(210,500),(360,435),(510,500),(530,620),(360,650)))]
def house():
    return [part("#f1d6a3",shape((220,560),(500,560),(500,830),(220,830))),part("#bd8171",shape((170,560),(360,390),(550,560))),part("#9e765a",shape((325,680),(395,680),(395,830),(325,830))),part("#a7d0df",shape((250,610),(300,610),(300,670),(250,670))),part("#a7d0df",shape((420,610),(470,610),(470,670),(420,670)))]
def cup():
    return [part("#9cbcd4",oval(500,620,75,85)),part("#faf8ef",oval(500,620,40,50)),part("#b7cde2",shape((210,500),(470,500),(450,730),(340,780),(230,730))),part("#a47b65",oval(340,500,130,32))]
def umbrella():
    return [part("#9a806a",shape((350,550),(365,550),(365,800),(405,820),(430,790),(445,800),(420,845),(350,830))),part("#e8a0b8",shape((150,580),(210,450),(360,400),(510,450),(570,580),(460,560),(360,580),(260,560)))]
def pencil():
    return [part("#e9bb64",shape((270,470),(310,430),(490,720),(450,760))),part("#e8c5a2",shape((450,760),(490,720),(520,810))),part("#4c5055",shape((490,780),(510,775),(520,810)))]
def clock():
    return [part("#b1a0d8",oval(360,620,165,165)),part("#fff4df",oval(360,620,140,140)),part("#53666b",shape((350,620),(350,510),(365,510),(370,620),(440,650),(435,665)))]
def guitar():
    return [part("#bd946e",shape((345,400),(375,400),(385,660),(335,660))),part("#e7b47a",shape((360,580),(440,590),(430,660),(490,740),(450,820),(270,820),(230,740),(290,660),(280,590))),part("#795c4b",oval(360,690,43,43))]
def snowman():
    return [part("#d9e8ef",oval(360,745,145,145)),part("#e7eff4",oval(360,515,105,105)),part("#35434a",oval(325,495,10,12)),part("#35434a",oval(395,495,10,12)),part("#e9a35d",shape((360,520),(420,540),(360,550))),part("#d97b83",shape((265,595),(455,595),(450,625),(265,625)))]
def moon():
    return [part("#e8d8a1",shape((420,440),(290,450),(210,570),(230,720),(360,780),(490,720),(390,690),(330,590),(350,490)))]
def mountain():
    return [part("#91aab8",shape((130,800),(350,420),(590,800))),part("#e8eff2",shape((275,550),(350,420),(430,555),(385,535),(350,570),(320,535)))]
def bus():
    return [part("#e9b85d",shape((145,520),(560,520),(580,710),(145,710))),part("#b4d9e7",shape((170,545),(535,545),(535,620),(170,620))),part("#35434a",oval(240,720,48,48)),part("#35434a",oval(490,720,48,48))]
def submarine():
    return [part("#d9a65d",shape((340,570),(340,480),(420,480),(420,570))),part("#e8bc69",oval(350,650,205,95)),part("#9bc8df",oval(250,640,35,35)),part("#9bc8df",oval(350,640,35,35)),part("#9bc8df",oval(450,640,35,35))]
def watermelon():
    return [part("#78ae70",shape((170,540),(550,540),(500,720),(360,780),(220,720))),part("#e78b91",shape((195,555),(525,555),(480,700),(360,750),(240,700)))]+[part("#59494a",oval(x,y,8,13)) for x,y in [(280,610),(360,650),(440,610),(320,700),(400,700)]]
def cactus():
    return [part("#83b78a",shape((315,760),(310,470),(360,410),(410,470),(410,760))),part("#83b78a",shape((320,650),(240,650),(210,550),(230,520),(260,550),(270,600),(320,600))),part("#83b78a",shape((400,600),(460,600),(475,510),(510,510),(520,620),(400,660))),part("#c38d70",shape((250,750),(470,750),(435,880),(285,880)))]
CAT += [("Strawberry",berry,"still"),("Butterfly",butterfly,"fly"),("House",house,"still"),("Orange",orange,"still"),("Turtle",turtle,"swim"),("Umbrella",umbrella,"sway"),("Banana",banana,"still"),("Ladybug",ladybug,"drift"),("Cup",cup,"still"),("Jellyfish",jellyfish,"drift"),("Pencil",pencil,"still"),("Bus",bus,"drive"),("Clock",clock,"still"),("Snowman",snowman,"still"),("Guitar",guitar,"still"),("Moon",moon,"glow"),("Mountain",mountain,"still"),("Submarine",submarine,"sail"),("Watermelon",watermelon,"still"),("Cactus",cactus,"sway")]

def render(index, output='video.mp4'):
    name,build,motion=CAT[index]
    parts=[]
    for col,p in build():
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        u=np.linspace(0,s[-1],max(2,int(s[-1]/2)))
        parts.append((col,np.column_stack([np.interp(u,s,p[:,j]) for j in range(2)])))
    total=sum(len(p) for _,p in parts)
    font=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",n)
    title,small=font(52),font(29)
    proc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","720x1280","-r","30","-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p","-preset","veryfast",output],stdin=subprocess.PIPE)
    for i in range(480):
        t=i/30; m=max(0,t-10); dx=dy=0
        if motion=="swim": dx=-140*m;dy=10*math.sin(m*3)
        elif motion=="drive": dx=140*m
        elif motion=="rise": dy=-150*m
        elif motion=="sail": dx=95*m;dy=7*math.sin(m*3)
        elif motion=="fall": dy=min(300,70*m);dx=25*math.sin(m*2)
        elif motion=="fly": dy=-100*m;dx=40*m
        if name=="Butterfly": dx=110*m;dy=-115*m
        elif motion=="drift": dx=65*m
        elif motion=="orbit": dx=30*math.sin(m);dy=12*math.sin(m*2)
        im=Image.new("RGB",(720,1280),"#faf8ef");d=ImageDraw.Draw(im)
        d.text((360,145),"DRAW & DISCOVER",font=small,fill="#58776a",anchor="mm")
        d.text((360,220),name,font=title,fill="#354d43",anchor="mm")
        reveal=min(1,t/7.5)*total; offset=0; alpha=min(1,max(0,(t-7.5)/2.5))
        for col,p in parts:
            n=len(p); k=max(0,min(n,int(reveal-offset)));offset+=n
            if k<2: continue
            q=p.copy()
            if name=="Butterfly" and m>0 and offset<=sum(len(z) for _,z in parts[:2]):
                flap=1-.78*(.5-.5*math.cos(m*math.tau*3.5))*min(1,m*4)
                q[:,0]=360+(q[:,0]-360)*flap
            q[:,0]+=dx;q[:,1]+=dy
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
    open("selected_topic.txt","w").write(name)
if __name__=="__main__":
    import argparse, json
    from pathlib import Path
    parser=argparse.ArgumentParser(description="Universal procedural drawing catalog")
    parser.add_argument("--index",default="auto",help="catalog index or auto for next unused design")
    parser.add_argument("--output",default="video.mp4")
    parser.add_argument("--list",action="store_true")
    args=parser.parse_args()
    if args.list:
        for i,(name,_,motion) in enumerate(CAT):
            print(f"{i}: {name} ({motion})")
        raise SystemExit(0)
    used=set(json.loads(Path("world_history.json").read_text())) if Path("world_history.json").exists() else set()
    if args.index=="auto":
        available=[i for i,(name,_,_) in enumerate(CAT) if name not in used]
        if not available:
            raise SystemExit("All catalog designs have been used; add new designs before repeating.")
        index=available[0]
    else:
        index=int(args.index)
        if not 0<=index<len(CAT):
            raise SystemExit(f"Index must be between 0 and {len(CAT)-1}")
    render(index,args.output)
