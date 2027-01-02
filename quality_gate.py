import json, subprocess, sys
from pathlib import Path
import numpy as np
p=sys.argv[1]
def run(*args):
    return subprocess.check_output(args)
info=json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",p))
v=next(s for s in info["streams"] if s["codec_type"]=="video")
duration=float(info["format"]["duration"])
assert (v["width"],v["height"]) in {(720,1280),(1080,1920)}, "Wrong dimensions"
assert v["codec_name"]=="h264", "Wrong codec"
assert v["r_frame_rate"]=="30/1", "Wrong frame rate"
subprocess.run(["ffmpeg","-v","error","-xerror","-i",p,"-f","null","-"],check=True)
def sample(t):
    raw=run("ffmpeg","-v","error","-ss",str(t),"-i",p,"-frames:v","1","-vf","scale=180:320","-f","rawvideo","-pix_fmt","rgb24","-")
    return np.frombuffer(raw,dtype=np.uint8).reshape(320,180,3).astype(float)[75:255,12:168]
def ink(a):
    return a.min(axis=2)<175
def chroma(a):
    return a.max(axis=2)-a.min(axis=2)
timeline_path=Path(p).with_name("tutorial_timeline.json")
if timeline_path.exists():
    t=json.loads(timeline_path.read_text())
    assert abs(duration-t["duration"])<.25 and 40<=duration<=361, "Wrong tutorial duration"
    assert (v["width"],v["height"])==(1080,1920), "Tutorial must be Full HD"
    stages=t["stages"]
    assert len(stages)>=2, "Not enough distinct drawing steps"
    previous=sample(.1)
    last_end=0.
    for s in stages:
        assert abs(s["start"]-last_end)<.01, "Timeline gap"
        assert s["draw_end"]-s["start"]>=9.99, "Drawing step too fast"
        assert s["end"]-s["draw_end"]>=3.49, "Step needs a pause"
        complete=sample(s["draw_end"]+.5)
        still=sample(s["draw_end"]+2.75)
        change=np.abs(complete-previous)
        assert (change.max(axis=2)>12).sum()>4, "Step doesn't add visible lines"
        assert np.mean(np.abs(complete-still))<.8, "Artwork moves during study pause"
        previous=complete
        last_end=s["end"]
    assert abs(t["color_start"]-last_end)<.01
    assert t["color_end"]-t["color_start"]>=13.9, "Colour phase too fast"
    draw=previous
    colored=sample(t["color_end"]+.5)
    assert np.mean(np.abs(draw-colored))>.2, "No colouring change"
    if "animation_start" in t:
        start=t["animation_start"]
        assert start-t["color_end"]>=3.9, "Completed drawing needs a study pause"
        assert duration-start>=11.9, "Animated finish is too short"
        assert np.mean(np.abs(colored-sample(start-.5)))<.8, "Finished artwork moves too early"
        moving=[sample(start+x) for x in (1.,3.,5.,7.,9.,11.)]
        assert max(np.mean(np.abs(moving[i]-moving[i+1])) for i in range(len(moving)-1))>.2, "Animation has no visible motion"
    else:
        assert duration-t["color_end"]>=6.8, "Final artwork needs viewing time"
        assert np.mean(np.abs(colored-sample(duration-1)))<.8, "Finished art must remain still for study"
else:
    assert 14<=duration<=20, "Wrong legacy video duration"
    frames=[sample(t) for t in [2,5,7.5,9.5,11,13.5]]
    for region in frames[1:5]:
        assert region.std()>3, "Blank artwork region"
    assert np.mean(np.abs(frames[0]-frames[2]))>0.2, "Drawing does not progress"
    assert np.mean(np.abs(frames[2]-frames[4]))>0.2, "No colouring change"
    assert np.mean(np.abs(frames[4]-frames[5]))>0.03, "No final motion"
    draw, colored=frames[2:4]
mask=ink(draw)
assert mask.sum()>45, "Insufficient outline detail"
assert mask.sum()<mask.size*.75, "Artwork too dense"
ys,xs=np.where(mask)
assert xs.max()-xs.min()>15 and ys.max()-ys.min()>15, "Artwork too small"
assert not (mask[:,0].sum()>5 or mask[:,-1].sum()>5), "Drawing clipped horizontally"
assert (chroma(colored)>35).sum()>(chroma(draw)>35).sum()+20, "Insufficient color added"
print("Technical and tutorial pacing checks passed; aesthetic quality requires visual review.")
