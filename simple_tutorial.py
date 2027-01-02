"""Original, uncluttered vector drawing tutorials, with a visibly animated finish.

Each motif uses authored organic Bezier outlines, not automated texture tracing.
No network requests, paid APIs, or external artwork.
"""
from dataclasses import dataclass
from pathlib import Path
import argparse, json, math, random, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H,FPS=1080,1920,30
PAPER="#faf8f2"
INK="#283c47"
AW,AH=960,760
ORIGIN=((W-AW)//2,(H-AH)//2)
TAU=math.tau

@dataclass
class Part:
    name: str
    path: str
    stage: int
    fill: str|None=None
    group: str="body"
    width: int=5

def P(name,path,stage,fill=None,group="body",width=5):
    return Part(name,path,stage,fill,group,width)

def sample_path(path):
    tokens=re.findall(r"[MCQLZ]|[-+]?(?:\d*\.\d+|\d+)",path)
    pts=[];i=0;current=None;first=None
    def xy():
        nonlocal i
        q=np.array([float(tokens[i]),float(tokens[i+1])]);i+=2;return q
    while i<len(tokens):
        op=tokens[i];i+=1
        if op=="M":
            current=xy();first=current.copy();pts.append(current)
        elif op=="L":
            q=xy();n=max(2,int(np.linalg.norm(q-current)/2))
            pts.extend(current+(q-current)*t for t in np.linspace(0,1,n)[1:]);current=q
        elif op in ("C","Q"):
            a=current;b=xy();c=xy();d=xy() if op=="C" else c
            length=sum(np.linalg.norm(v-u) for u,v in zip([a,b,c],[b,c,d]))
            for t in np.linspace(0,1,max(5,int(length/2)))[1:]:
                if op=="C": q=(1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
                else:q=(1-t)**2*a+2*(1-t)*t*b+t*t*c
                pts.append(q)
            current=d
        elif op=="Z":
            if np.linalg.norm(current-first)>.001:
                n=max(2,int(np.linalg.norm(current-first)/2))
                pts.extend(current+(first-current)*t for t in np.linspace(0,1,n)[1:])
            current=first
        elif op==" ": continue
        else: raise ValueError(op)
    return np.asarray(pts,dtype=float)

# Original designs; each part remains recognizable without colour.
def whale():
    return [
      P("Tail flukes","M 675 344 C 730 330 754 289 754 235 C 792 246 826 270 836 304 C 855 271 881 250 917 247 C 910 315 874 355 824 370 C 785 385 742 389 690 384 Z",1,"#528fbf","tail"),
      P("Rounded body","M 100 356 C 100 222 227 165 382 172 C 526 177 626 248 701 331 C 723 350 726 377 694 397 C 621 459 526 506 384 519 C 226 534 104 486 100 356 Z",0,"#72b6d7"),
      P("Belly curve","M 120 407 C 185 471 320 491 436 475 C 544 461 614 427 687 390 C 631 458 521 507 384 519 C 255 535 150 495 120 407 Z",2,"#d2edf1","body",4),
      P("Flipper","M 420 377 C 446 385 486 429 484 465 C 457 497 407 473 377 427 C 369 410 390 384 420 377 Z",1,"#4e98c4","flipper"),
      P("Eye","M 215 312 C 208 298 218 282 233 286 C 248 289 252 306 243 317 C 236 327 221 324 215 312 Z",2,"#283c47","body",3),
      P("Smile","M 137 365 C 155 382 179 383 195 367",2,None,"body",4),
      P("Cheek","M 258 349 C 266 340 280 342 285 351 C 289 362 272 369 262 363 C 258 360 256 355 258 349 Z",2,"#f1abaf","body",2),
      P("Belly mark","M 187 458 C 237 482 297 487 345 483",2,None,"body",3),
    ],["Draw the whale's body","Add the tail and flipper","Draw the face and belly"]

def turtle():
    return [
      P("Back flipper","M 603 410 C 669 424 720 472 706 528 C 660 542 613 505 580 454 Z",1,"#73ad78","back"),
      P("Shell","M 188 392 C 194 258 310 197 466 207 C 607 214 691 313 673 414 C 631 499 312 511 188 392 Z",0,"#c8a75a"),
      P("Head","M 648 335 C 687 276 767 270 814 314 C 861 363 819 413 765 417 C 729 419 698 403 656 410 Z",1,"#8dc88b"),
      P("Front flipper","M 535 424 C 576 441 584 514 547 571 C 502 596 466 555 484 511 C 489 467 507 441 535 424 Z",1,"#70b781","front"),
      P("Tail","M 190 390 C 145 365 125 375 110 395 C 146 424 169 431 197 428 Z",1,"#8dc88b"),
      P("Shell pattern","M 295 250 C 340 232 407 236 440 258 C 467 307 452 361 415 385 C 367 387 310 365 279 330 C 273 297 282 270 295 250 Z",2,"#e3bd69","body",4),
      P("Shell seam","M 440 258 C 492 246 542 264 578 300 C 591 346 557 375 511 391 C 470 389 445 366 443 347",2,None,"body",4),
      P("Eye","M 774 328 C 759 317 747 332 752 345 C 758 359 781 353 783 340 C 784 335 780 330 774 328 Z",2,"#283c47","body",3),
      P("Smile","M 789 376 C 800 387 811 386 819 377",2,None,"body",3),
    ],["Draw the curved shell","Add the head and flippers","Finish the shell and face"]

def snail():
    return [
      P("Body","M 142 478 C 220 453 258 422 339 419 C 484 416 608 446 664 385 C 677 364 676 313 719 296 C 781 273 826 315 818 377 C 810 443 786 492 708 512 C 568 546 300 541 175 527 C 137 523 126 495 142 478 Z",0,"#e6a77b"),
      P("Shell","M 252 432 C 195 336 234 202 373 166 C 502 133 641 204 655 334 C 668 435 595 478 482 480 C 398 482 306 470 252 432 Z",1,"#e3b25a","shell"),
      P("Spiral","M 480 424 C 567 420 605 354 578 286 C 544 214 422 207 363 266 C 310 320 337 391 410 395 C 471 397 510 347 478 305 C 450 271 393 286 394 330 C 395 353 416 360 433 345",1,None,"shell",5),
      P("Left feeler","M 731 307 C 717 271 694 240 670 222",2,None,"feelers",5),
      P("Right feeler","M 774 300 C 791 264 816 240 839 222",2,None,"feelers",5),
      P("Left tip","M 658 219 Q 665 202 679 211 Q 695 219 679 234 Q 664 241 658 219 Z",2,"#e6a77b","feelers",3),
      P("Right tip","M 829 222 Q 834 205 851 213 Q 864 225 848 236 Q 835 240 829 222 Z",2,"#e6a77b","feelers",3),
      P("Eye","M 755 340 Q 745 326 734 340 Q 731 354 744 357 Q 759 355 755 340 Z",2,INK,"body",3),
      P("Smile","M 771 381 Q 789 396 804 380",2,None,"body",4),
    ],["Draw the snail's soft body","Draw the shell and spiral","Add feelers, eye and smile"]

def jellyfish():
    return [
      P("Left tentacle","M 323 375 C 301 442 351 473 329 537 C 306 597 331 636 352 662",1,None,"tentacle0",7),
      P("Middle left tentacle","M 404 385 C 453 459 375 494 416 566 C 442 605 414 646 409 680",1,None,"tentacle1",7),
      P("Middle right tentacle","M 500 385 C 465 457 523 514 495 575 C 474 616 515 650 530 670",1,None,"tentacle2",7),
      P("Right tentacle","M 586 375 C 647 445 559 493 608 552 C 637 594 605 624 606 654",1,None,"tentacle3",7),
      P("Bell","M 206 352 C 209 224 311 151 458 150 C 607 148 723 254 718 352 C 703 388 647 405 607 387 C 550 418 513 411 460 393 C 409 416 359 412 313 387 C 279 405 223 389 206 352 Z",0,"#c7a8e6"),
      P("Left eye","M 377 305 C 361 289 342 306 350 323 C 357 339 381 331 382 315 Z",2,INK,"body",3),
      P("Right eye","M 565 305 C 549 289 530 306 538 323 C 545 339 569 331 570 315 Z",2,INK,"body",3),
      P("Smile","M 429 341 Q 459 368 489 341",2,None,"body",4),
      P("Bell highlight","M 294 267 C 335 224 393 204 437 206",2,None,"body",3),
    ],["Draw the jellyfish bell","Add the four flowing tentacles","Finish the face and highlight"]

def ladybug():
    return [
      P("Left top leg","M 326 300 C 275 275 244 284 209 262",1,None,"leg0",7),
      P("Left middle leg","M 285 385 C 230 378 194 408 160 393",1,None,"leg1",7),
      P("Left lower leg","M 310 474 C 268 498 245 531 209 533",1,None,"leg2",7),
      P("Right top leg","M 622 300 C 677 275 708 284 743 262",1,None,"leg3",7),
      P("Right middle leg","M 659 385 C 714 378 750 408 785 393",1,None,"leg4",7),
      P("Right lower leg","M 632 474 C 677 498 700 531 740 533",1,None,"leg5",7),
      P("Head","M 355 226 C 354 143 418 107 472 109 C 541 113 591 159 589 230 Z",1,"#344857"),
      P("Left wing","M 473 220 C 372 202 280 271 272 389 C 266 490 359 566 473 560 Z",0,"#e56a5e","wingL"),
      P("Right wing","M 473 220 C 575 202 666 271 674 389 C 680 490 587 566 473 560 Z",0,"#e56a5e","wingR"),
      P("Left antenna","M 418 130 Q 396 83 367 76",1,None,"body",5),
      P("Right antenna","M 530 130 Q 554 83 583 76",1,None,"body",5),
      P("Left upper spot","M 343 311 Q 368 290 389 312 Q 410 336 386 356 Q 360 370 340 350 Q 327 331 343 311 Z",2,INK,"wingL",3),
      P("Left lower spot","M 365 435 Q 392 415 411 445 Q 422 470 396 485 Q 367 495 350 471 Q 341 450 365 435 Z",2,INK,"wingL",3),
      P("Right upper spot","M 603 311 Q 578 290 557 312 Q 536 336 560 356 Q 586 370 606 350 Q 619 331 603 311 Z",2,INK,"wingR",3),
      P("Right lower spot","M 581 435 Q 554 415 535 445 Q 524 470 550 485 Q 579 495 596 471 Q 605 450 581 435 Z",2,INK,"wingR",3),
      P("Eye left","M 425 166 Q 406 160 405 178 Q 408 193 425 186 Q 439 177 425 166 Z",2,"#fff6e9","body",3),
      P("Eye right","M 519 166 Q 538 160 539 178 Q 536 193 519 186 Q 505 177 519 166 Z",2,"#fff6e9","body",3),
    ],["Draw the two curved wings","Add the head, legs and feelers","Add spots and eyes"]

def octopus():
    out=[]
    for i,c in enumerate([270,325,385,445,505,565,625,680]):
        # Eight separately bending arms with curved, tapered tips.
        end=c+(i-3.5)*28; y=570+int(27*math.cos(i*1.6))
        d=f"M {c-27} 365 C {c-35} 443 {end-65} {y-70} {end-28} {y} C {end-4} {y+31} {end+35} {y+13} {end+35} {y-15} C {end+5} {y-2} {c+30} 444 {c+27} 373 Z"
        out.append(P(f"Arm {i+1}",d,1,"#d28fae",f"arm{i}",4))
    out += [
      P("Head","M 235 348 C 216 206 318 128 468 130 C 626 132 720 225 701 348 C 682 420 260 420 235 348 Z",0,"#e5a4c1"),
      P("Left eye","M 375 289 Q 351 271 345 294 Q 342 316 364 320 Q 386 314 375 289 Z",2,INK,"body",3),
      P("Right eye","M 563 289 Q 539 271 533 294 Q 530 316 552 320 Q 574 314 563 289 Z",2,INK,"body",3),
      P("Smile","M 420 344 Q 462 382 504 344",2,None,"body",4)]
    return out,["Draw the rounded head","Draw eight flowing arms","Finish the eyes and smile"]

CATALOG={"whale":("Little whale",whale),"snail":("Garden snail",snail),
         "turtle":("Sea turtle",turtle),"jellyfish":("Jellyfish",jellyfish),
         "ladybug":("Ladybug",ladybug),"octopus":("Little octopus",octopus)}

def rotate(points,center,angle):
    q=points-np.asarray(center)
    c,s=math.cos(angle),math.sin(angle)
    return q@np.array([[c,s],[-s,c]])+center

def motion(topic,p,group,t):
    # Every animation starts at the completed drawing's exact pose.
    fade=min(1,t/1.0); a=math.sin(TAU*t/1.8)*fade
    p=p.copy(); x,y=p[:,0].copy(),p[:,1].copy()
    if topic=="whale":
        if group=="tail":p=rotate(p,(700,366),.19*a)
        if group=="flipper":p=rotate(p,(420,396),.16*math.sin(TAU*t/2.2)*fade)
        p[:,0]+=28*math.sin(t*1.1)*fade
        p[:,1]+=19*math.sin(t*1.6)*fade
    elif topic=="turtle":
        if group=="front":p=rotate(p,(537,442),.27*a)
        if group=="back":p=rotate(p,(610,430),-.22*a)
        p[:,0]+=24*math.sin(t*.9)*fade;p[:,1]+=17*math.sin(t*1.5)*fade
    elif topic=="snail":
        if group=="feelers":p=rotate(p,(755,302),.1*a)
        p[:,0]+=min(t/10,1)*65;p[:,1]+=5*math.sin(t*4)*fade
    elif topic=="jellyfish":
        if group.startswith("tentacle"):
            j=int(group[-1]);p[:,0]+=24*np.clip((y-380)/300,0,1)*np.sin(y/65+3*t+j)*fade
        p[:,0]=460+(p[:,0]-460)*(1+.045*a)
        p[:,1]+=25*math.sin(t*1.6)*fade
    elif topic=="ladybug":
        if group.startswith("leg"):
            j=int(group[-1]);p[:,1]+=15*np.sin(t*6+j)*np.clip(abs(x-473)/270,0,1)*fade
        if group=="wingL":p=rotate(p,(473,220),-.17*max(0,a))
        if group=="wingR":p=rotate(p,(473,220),.17*max(0,a))
        p[:,0]+=30*math.sin(t*1.3)*fade;p[:,1]+=12*math.sin(t*2)*fade
    elif topic=="octopus":
        if group.startswith("arm"):
            j=int(group[3:]);p[:,0]+=21*np.clip((y-370)/240,0,1)*np.sin(3*t+y/65+j)*fade
        p[:,1]+=21*math.sin(t*1.5)*fade
    return p

def variant(parts,edition,topic):
    if edition==1:return parts
    # Variation changes actual geometry as well as colour, keeping the same
    # recognizable subject. A topic is not repeated within the initial cycle.
    rng=random.Random(f"{topic}:{edition}")
    sx=rng.uniform(.91,1.02);sy=rng.uniform(.9,1.07)
    hue=rng.uniform(-.09,.09)
    import colorsys
    result=[]
    for part in parts:
        fill=part.fill
        if fill and fill!=INK:
            r,g,b=tuple(int(fill[i:i+2],16)/255 for i in (1,3,5))
            h,s,v=colorsys.rgb_to_hsv(r,g,b);r,g,b=colorsys.hsv_to_rgb((h+hue)%1,s,v)
            fill="#%02x%02x%02x"%(round(r*255),round(g*255),round(b*255))
        result.append((part,fill,sx,sy))
    return result

def choose_topic(used):
    used={x.casefold() for x in used}
    for edition in range(1,100000):
        for key,(title,_) in CATALOG.items():
            name=title if edition==1 else f"{title} – design {edition}"
            if name.casefold() not in used and f"simple:{key}:{edition}" not in used:
                return key,edition,name
    raise RuntimeError("No unused design")

def render(topic,edition,title,output="video.mp4",preview=False):
    parts,labels=CATALOG[topic][1]()
    variants=variant(parts,edition,topic)
    if edition==1:variants=[(p,p.fill,1.,1.) for p in parts]
    data=[]
    for p,fill,sx,sy in variants:
        q=sample_path(p.path)
        q[:,0]=480+(q[:,0]-480)*sx;q[:,1]=380+(q[:,1]-380)*sy
        data.append((p,q,fill))
    # The drawing order differs from the final layer order, which keeps joints
    # under their proper bodies instead of double outlines.
    stages=[];clock=0.
    for index,label in enumerate(labels):
        items=[(p,q) for p,q,_ in data if p.stage==index]
        lengths=[np.linalg.norm(np.diff(q,axis=0),axis=1).sum() for _,q in items]
        # 160–200 pixels/s on large contours, at least ten seconds per stage.
        draw=max(10.,sum(lengths)/200)
        durations=np.asarray(lengths)/sum(lengths)*draw
        stages.append({"label":label,"start":clock,"draw_end":clock+draw,"end":clock+draw+3.5,
                       "items":items,"offsets":np.r_[0,np.cumsum(durations)]})
        clock+=draw+3.5
    color_start=clock;color_end=clock+14;animation_start=color_end+4;duration=animation_start+12
    frames=math.ceil(duration*FPS);duration=frames/FPS
    font=lambda n:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",n)
    def page(label,step,paused=False):
        im=Image.new("RGB",(W,H),PAPER);d=ImageDraw.Draw(im)
        title_size=66
        while font(title_size).getlength(title)>W-80:title_size-=2
        d.text((W//2,207),title,font=font(title_size),fill=INK,anchor="mm")
        d.text((W//2,323),f"STEP {step} OF 4" if step<=4 else "NOW IT MOVES!",font=font(36),fill="#67817d",anchor="mm")
        size=49
        while font(size).getlength(label)>W-80:size-=2
        d.text((W//2,400),label,font=font(size),fill=INK,anchor="mm")
        if paused:d.text((W//2,1510),"Pause and copy",font=font(43),fill="#67817d",anchor="mm")
        return im
    headers=[(page(s["label"],i+1),page(s["label"],i+1,True)) for i,s in enumerate(stages)]
    color_page=page("Colour your completed drawing",4)
    final_page=page("Your drawing is complete!",4,True)
    anim_page=page({"whale":"Watch the whale swim","turtle":"Watch the turtle paddle","snail":"Watch the snail crawl",
                    "jellyfish":"Watch the tentacles float","ladybug":"Watch its wings and legs move","octopus":"Watch all eight arms move"}[topic],5)
    def line(d,q,width,color=INK):
        if len(q)>=2:d.line([tuple(v) for v in q],fill=color,width=width,joint="curve")
    def finished(t=None,alpha=1.):
        im=Image.new("RGB",(AW,AH),PAPER);d=ImageDraw.Draw(im)
        for part,q,fill in data:
            if t is not None:q=motion(topic,q,part.group,t)
            if fill:
                from PIL import ImageColor
                a=np.array(ImageColor.getrgb(PAPER));b=np.array(ImageColor.getrgb(fill))
                fc=tuple(np.round(a+(b-a)*alpha).astype(int))
                d.polygon([tuple(v) for v in q],fill=fc)
            line(d,q,part.width)
        # A subtle water spout is a new animation event, not a drawing shortcut.
        if t is not None and topic=="whale":
            phase=t%3.5
            if .1<phase<1.5:
                for i in range(4):
                    u=(phase-.1)/1.4
                    xx=352+(i-1.5)*30*u
                    yy=166-110*math.sin(math.pi*u)-i*7
                    d.ellipse((xx-5,yy-9,xx+5,yy+9),fill="#78bbd9")
        return im
    outline=Image.new("RGB",(AW,AH),PAPER);od=ImageDraw.Draw(outline)
    for s in stages:
        for part,q in s["items"]:line(od,q,part.width)
    outline.save("outline.png");finished().save("reference.png")
    preview_at={int((s["draw_end"]+1)*FPS) for s in stages}|{int((color_end+1)*FPS),int((animation_start+3)*FPS),frames-1}
    proc=None if preview else subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","19","-threads","4","-pix_fmt","yuv420p","-movflags","+faststart",output],stdin=subprocess.PIPE)
    try:
        for frame in range(frames):
            if preview and frame not in preview_at:continue
            t=frame/FPS
            if t<color_start:
                art=Image.new("RGB",(AW,AH),PAPER);d=ImageDraw.Draw(art)
                active=next(i for i,s in enumerate(stages) if t<s["end"])
                s=stages[active];paused=t>=s["draw_end"]
                for old in stages[:active]:
                    for p,q in old["items"]:line(d,q,p.width)
                pen=None;elapsed=t-s["start"]
                for i,(p,q) in enumerate(s["items"]):
                    f=float(np.clip((elapsed-s["offsets"][i])/(s["offsets"][i+1]-s["offsets"][i]),0,1))
                    n=int(f*len(q))
                    if n>=2:line(d,q[:n],p.width)
                    if 0<f<1 and n:pen=q[n-1]
                im=headers[active][int(paused)].copy();progress=min(1,elapsed/(s["draw_end"]-s["start"]))
                im.paste(art,ORIGIN)
                if pen is not None and not paused:
                    px,py=pen+ORIGIN;pd=ImageDraw.Draw(im)
                    pd.line((px,py,px+40,py-62),fill="#b08758",width=9)
                    pd.line((px,py,px+8,py-13),fill=INK,width=4)
            elif t<color_end:
                im=color_page.copy();progress=(t-color_start)/14
                im.paste(finished(alpha=progress),ORIGIN)
            elif t<animation_start:
                im=final_page.copy();progress=1;im.paste(finished(),ORIGIN)
            else:
                im=anim_page.copy();progress=1;im.paste(finished(t-animation_start),ORIGIN)
            d=ImageDraw.Draw(im);d.rounded_rectangle((170,1630,910,1647),radius=8,fill="#e0e5df")
            if progress>0:d.rounded_rectangle((170,1630,170+int(740*min(1,progress)),1647),radius=8,fill="#66877e")
            if preview:im.save(f"step-{frame:05d}.jpg",quality=94)
            else:proc.stdin.write(im.tobytes())
        if proc:
            proc.stdin.close()
            if proc.wait():raise RuntimeError("ffmpeg failed")
    finally:
        if proc and proc.poll() is None:proc.kill();proc.wait()
    meta={"title":title,"id":f"simple:{topic}:{edition}","credit":"Original procedural illustration"}
    Path("reference_source.json").write_text(json.dumps(meta,indent=2))
    Path("selected_topic.txt").write_text(title)
    Path("selected_svg.txt").write_text(meta["id"])
    Path("caption.txt").write_text(f"Draw and animate a {title.lower()}! Follow each step. #Drawing #Animation #EasyDrawing #Art")
    timeline={"duration":duration,"stages":[{k:s[k] for k in ("label","start","draw_end","end")} for s in stages],
        "color_start":color_start,"color_end":color_end,"animation_start":animation_start,"final_hold":4.0,"animation_end":duration}
    Path("tutorial_timeline.json").write_text(json.dumps(timeline,indent=2))
    print(f"{title}: {duration:.1f}s, {len(stages)} drawing stages and 12s animated finish",flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--topic",choices=list(CATALOG))
    parser.add_argument("--edition",type=int,default=1)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--output",default="video.mp4")
    args=parser.parse_args()
    if args.topic:
        key,edition=args.topic,args.edition
        title=CATALOG[key][0]+(f" – design {edition}" if edition>1 else "")
    else:
        h=Path("world_history.json");used=json.loads(h.read_text()) if h.exists() else []
        key,edition,title=choose_topic(used)
    render(key,edition,title,args.output,args.preview)
if __name__=="__main__":main()
