import json, subprocess, sys
import numpy as np
p=sys.argv[1]
def run(*args):
    return subprocess.check_output(args)
info=json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",p))
v=next(s for s in info["streams"] if s["codec_type"]=="video")
duration=float(info["format"]["duration"])
assert (v["width"],v["height"]) in {(720,1280),(1080,1920)}, "Wrong dimensions"
assert 14<=duration<=20, "Wrong duration"
assert v["codec_name"]=="h264", "Wrong codec"
assert v["r_frame_rate"]=="30/1", "Wrong frame rate"
subprocess.run(["ffmpeg","-v","error","-xerror","-i",p,"-f","null","-"],check=True)
frames=[]
for t in [2,5,7.5,9.5,11,13.5]:
    raw=run("ffmpeg","-v","error","-ss",str(t),"-i",p,"-frames:v","1","-vf","scale=180:320","-f","rawvideo","-pix_fmt","rgb24","-")
    frame=np.frombuffer(raw,dtype=np.uint8).reshape(320,180,3).astype(float)
    region=frame[75:255,12:168]
    if t in (5,7.5,9.5,11):
        assert region.std()>3, "Blank artwork region"
    frames.append(region)
assert np.mean(np.abs(frames[0]-frames[2]))>0.2, "Drawing does not progress"
assert np.mean(np.abs(frames[2]-frames[4]))>0.2, "No colouring change"
assert np.mean(np.abs(frames[4]-frames[5]))>0.03, "No final motion"
# Measure artwork before movement, excluding titles and captions.
draw=frames[2]
colored=frames[3]
def ink(a):
    return a.min(axis=2)<175
def chroma(a):
    return a.max(axis=2)-a.min(axis=2)
mask=ink(draw)
assert mask.sum()>45, "Insufficient outline detail"
assert mask.sum()<mask.size*.75, "Artwork too dense"
ys,xs=np.where(mask)
assert xs.max()-xs.min()>15 and ys.max()-ys.min()>15, "Artwork too small"
assert not (mask[:,0].sum()>5 or mask[:,-1].sum()>5), "Drawing clipped horizontally"
assert (chroma(colored)>35).sum()>(chroma(draw)>35).sum()+20, "Insufficient color added"
print("Technical and composition checks passed; aesthetic quality requires visual review.")
