import math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
W,H=720,1280
F=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
shapes=[
('#d8c3ad',(-105,-65),[(-151,-58,-153,-107,-125,-110),(-101,-116,-91,-88,-105,-65)]),
('#b89577',(34,-78),[(50,-65,56,-32,72,-13),(91,-8,91,0,70,0),(48,0,43,-5,39,-20),(26,-42,17,-62,34,-78)]),
('#c5a082',(-85,-60),[(-109,-37,-93,-13,-66,-12),(-35,-11,-20,-4,-27,0),(-43,4,-88,3,-100,-10),(-119,-30,-110,-53,-85,-60)]),
('#e7c8a6',(-120,-68),[(-140,-118,-103,-173,-49,-164),(0,-160,28,-136,50,-111),(70,-89,55,-53,25,-42),(-10,-24,-81,-24,-109,-43),(-116,-50,-119,-59,-120,-68)]),
('#e5c19d',(43,-126),[(22,-160,0,-203,8,-244),(14,-269,30,-259,40,-236),(57,-201,64,-161,62,-137),(57,-126,50,-123,43,-126)]),
('#f0d4b4',(67,-132),[(60,-173,62,-229,79,-260),(92,-282,108,-269,108,-246),(109,-204,94,-158,85,-132),(80,-123,72,-123,67,-132)]),
('#d99b9e',(77,-151),[(73,-184,79,-235,91,-251),(101,-261,99,-238,96,-222),(91,-193,85,-164,77,-151)]),
('#f2d6b7',(26,-116),[(27,-151,56,-170,83,-157),(108,-147,112,-125,119,-113),(140,-105,142,-89,126,-81),(106,-68,75,-73,53,-83),(35,-90,25,-103,26,-116)]),
('#f5e0c9',(24,-92),[(47,-94,56,-72,51,-52),(48,-37,32,-26,13,-30),(2,-47,6,-75,24,-92)]),
('#e9c7a5',(-83,-117),[(-49,-132,-19,-105,-26,-78),(-32,-58,-51,-48,-66,-35),(-47,-25,-13,-17,-12,-6),(-15,4,-49,4,-77,0),(-98,-4,-104,-21,-98,-41),(-116,-67,-111,-99,-83,-117)]),
('#f0d2b0',(42,-77),[(55,-71,53,-44,62,-24),(68,-15,85,-13,86,-5),(85,3,64,3,54,-1),(42,-7,38,-30,32,-48),(27,-64,30,-76,42,-77)]),
('#47342e',(90,-125),[(100,-133,108,-124,104,-115),(100,-106,90,-108,87,-116),(85,-120,87,-123,90,-125)]),
('#fff9ed',(96,-124),[(100,-127,103,-123,101,-120),(98,-117,94,-120,96,-124)]),
('#a66d70',(128,-105),[(136,-108,141,-104,137,-99),(133,-94,127,-99,128,-105)])]
def points(start, curves):
 p=np.array(start,float); arr=[p]
 for seg in curves:
  a,b,z=np.array(seg).reshape(3,2); t=np.linspace(0,1,35)[1:,None]; arr.extend((1-t)**3*p+3*(1-t)**2*t*a+3*(1-t)*t*t*b+t**3*z); p=z
 return np.array(arr)
paths=[(col,points(st,cv)) for col,st,cv in shapes]
bg=Image.new('RGB',(W,H),'#faf7ee'); d=ImageDraw.Draw(bg); d.text((360,120),'DRAW & BRING TO LIFE',font=F(22),fill='#59766b',anchor='mm'); d.text((360,185),'Little Rabbit',font=F(54),fill='#354d43',anchor='mm'); d.rounded_rectangle((45,300,675,1000),35,fill='#f4f4e8'); d.ellipse((65,770,655,940),fill='#e2e8cf'); d.line((45,855,675,855),fill='#8fa47b',width=2)
for j in range(18):
 x=60+j*34; y=880+12*math.sin(j*2); d.line((x,y,x-5,y-13),fill='#a4b88c',width=2); d.line((x,y,x+7,y-10),fill='#a4b88c',width=2)
proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','video.mp4'],stdin=subprocess.PIPE)
for i in range(540):
 t=i/30; active=t>=11; e=max(0,t-11); p=e%1; n=int(e); stride=112
 keys=[0,.20,.36,.60,.76,1.0]
 def interp(vals):
  k=min(4,max(0,np.searchsorted(keys,p,side='right')-1)); u=(p-keys[k])/(keys[k+1]-keys[k]); u=u*u*(3-2*u); return vals[k]*(1-u)+vals[k+1]*u
 lift=interp([0,0,22,65,0,0]) if active else 0
 x=315+stride*(n+p) if active else 315; y=855-lift
 stretch=interp([0,-.8,1,.8,.15,0]) if active else 0; im=bg.copy(); d=ImageDraw.Draw(im); d.ellipse((x-95+lift*.3,844,x+95-lift*.3,858),fill='#bdc7a9'); progress=min(len(paths),t/8*len(paths)); color=min(1,max(0,(t-8)/2)); pen=None
 for j,(col,base) in enumerate(paths):
  pts=base.copy(); pts[:,0]*=1+.08*stretch; pts[:,1]*=1-.07*stretch
  if active and j in (1,2,9,10):
   w=np.clip((pts[:,1]+78)/78,0,1)**1.2; front=j in (1,10)
   if front: dx=interp([0,-22,-35,42,36,0]); dy=interp([0,0,-22,-8,0,0])
   else: dx=interp([0,-22,-52,-36,35,0]); dy=interp([0,0,12,-15,-38,0])
   pts[:,0]+=w*dx; pts[:,1]+=w*(dy+(lift if (front and p>=.76) or (not front and p<=.20) else 0))
  if active and j in (4,5,6): pts[:,0]+=np.clip((-pts[:,1]-135)/125,0,1)*12*stretch
  pts+=[x,y]; xy=list(map(tuple,pts)); k=max(0,min(1,progress-j)); rgb=tuple(int(col[a:a+2],16) for a in (1,3,5)); fill=tuple(round(244*(1-color)+v*color) for v in rgb)
  if k>=1: d.polygon(xy,fill=fill); d.line(xy,fill='#624b3d' if j<11 and j!=6 else fill,width=3,joint='curve')
  elif k>0:
   n=max(2,int(k*len(xy))); d.line(xy[:n],fill='#624b3d',width=3,joint='curve'); pen=xy[n-1]
 if progress>=len(paths):
  d.arc((x+112,y-102,x+132,y-83),0,100,fill='#765447',width=2)
  for a in (-8,0,8): d.line((x+118,y-94,x+148,y-94+a),fill='#8c7462',width=1)
 if pen:
  a,b=pen; d.line((a,b,a+80,b-110),fill='#4b625a',width=14); d.line((a,b,a+10,b-14),fill='#292d2a',width=5)
 im.paste(bg.crop((675,300,720,1000)),(675,300)); im.paste(bg.crop((0,300,45,1000)),(0,300)); d=ImageDraw.Draw(im); d.text((360,1060),'Watch the rabbit hop!' if active else ('Adding colour...' if t>=8 else 'Drawing the rabbit...'),font=F(30),fill='#354d43',anchor='mm'); proc.stdin.write(np.asarray(im).tobytes())
proc.stdin.close(); assert proc.wait()==0
