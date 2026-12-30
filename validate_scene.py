import json, math, sys
def validate(scene):
    if not isinstance(scene,dict): raise ValueError("Expected scene object")
    if not isinstance(scene.get("topic"),str) or not scene["topic"].strip(): raise ValueError("Missing topic")
    parts=scene.get("parts")
    if not isinstance(parts,list) or not 1<=len(parts)<=80: raise ValueError("Invalid parts")
    names=set()
    for p in parts:
        name=p["name"]
        if name in names: raise ValueError("Duplicate part")
        if p.get("parent") is not None and p["parent"] not in names: raise ValueError("Parent must precede child")
        names.add(name)
        color=p["color"]
        if len(color)!=7 or color[0]!="#": raise ValueError("Invalid color")
        int(color[1:],16)
        pts=p["points"]
        if not 3<=len(pts)<=500: raise ValueError("Invalid path")
        for pt in pts:
            if len(pt)!=2 or not all(isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=1 for v in pt): raise ValueError("Invalid normalized coordinate")
        last=-1
        for k in p.get("keyframes",[]):
            t=k["t"]
            if not isinstance(t,(int,float)) or not last<t<=1 or t<0: raise ValueError("Invalid keyframe time")
            last=t
            for field in ("dx","dy","angle"):
                v=k.get(field,0)
                if not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>(360 if field=="angle" else 3): raise ValueError("Invalid transform")
    return scene
if __name__=="__main__":
    with open(sys.argv[1]) as f: validate(json.load(f))
    print("Scene structure valid; visual accuracy not verified")
