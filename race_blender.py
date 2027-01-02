"""Procedural, no-AI 3D Grand Prix animation renderer.

Quick CI preview: blender -b -t 2 --python race_blender.py -- --preview
Full master:     blender -b -t 4 --python race_blender.py -- --full
The preview is intentionally low-resolution/short. Full output is 1080x1920,
60 fps, 60 seconds. Rendering writes PNG frames then encodes a fast-start H.264 MP4.
"""
import argparse
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector

def args():
    raw = __import__("sys").argv
    raw = raw[raw.index("--") + 1:] if "--" in raw else []
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--full", action="store_true")
    p.add_argument("--output", default="grand_prix_preview.mp4")
    return p.parse_args(raw)

def material(name, color, metallic=0.0, roughness=0.42, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = roughness
    if emission:
        bs.inputs["Emission Color"].default_value = (*color, 1)
        bs.inputs["Emission Strength"].default_value = emission
    return m

def cube(name, loc, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Soft machined edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        o.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return o

def cylinder(name, loc, radius, depth, mat, rot=(0,0,0), vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    o=bpy.context.object
    o.name=name
    o.data.materials.append(mat)
    bevel=o.modifiers.new("Rounded rim", "BEVEL")
    bevel.width=.035
    bevel.segments=3
    o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return o

def torus(name, loc, major, minor, mat, rot=(math.pi/2,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=40, minor_segments=12, location=loc, rotation=rot)
    o=bpy.context.object
    o.name=name
    o.data.materials.append(mat)
    return o

def ribbon(name, rx, ry, width, z, mat, segments=256):
    verts=[]
    for i in range(segments):
        a=2*math.pi*i/segments
        for r in (1,-1):
            off=r*width/2
            verts.append(((rx+off)*math.cos(a),(ry+off)*math.sin(a),z))
    faces=[]
    for i in range(segments):
        j=(i+1)%segments
        faces.append((2*i,2*j,2*j+1,2*i+1))
    mesh=bpy.data.meshes.new(name+" mesh")
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(mat)
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    return ob

def line_loop(name, rx, ry, z, mat, bevel=.035, segments=256):
    cu=bpy.data.curves.new(name,"CURVE")
    cu.dimensions="3D"
    cu.bevel_depth=bevel
    cu.bevel_resolution=3
    sp=cu.splines.new("POLY")
    sp.points.add(segments-1)
    for i,p in enumerate(sp.points):
        a=2*math.pi*i/segments
        p.co=(rx*math.cos(a),ry*math.sin(a),z,1)
    sp.use_cyclic_u=True
    ob=bpy.data.objects.new(name,cu)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob

def text_obj(body, loc, size, mat, name):
    cu=bpy.data.curves.new(name,"FONT")
    cu.body=body
    cu.align_x="CENTER"
    cu.align_y="CENTER"
    cu.size=size
    cu.extrude=.006
    ob=bpy.data.objects.new(name,cu)
    bpy.context.collection.objects.link(ob)
    ob.location=loc
    ob.data.materials.append(mat)
    return ob

def car(name, paint, accent, glass, rubber, metal, start, speed, lane):
    root=bpy.data.objects.new(name+" animated chassis",None)
    bpy.context.collection.objects.link(root)
    root.empty_display_size=.3
    root.scale=(.48,.58,.82)
    def parent(o):
        o.parent=root
        return o
    parent(cube(name+" carbon floor",(0,0,.38),(1.65,3.55,.28),rubber,.15))
    # Tapered multi-station body shell: narrower nose, broad side pods, tapered tail.
    stations=[(-1.72,.36,.55),(-1.38,.70,.76),(-.72,.91,.82),(.42,.82,.82),(1.12,.62,.74),(1.72,.34,.58)]
    verts=[]
    for yy,ww,top in stations:
        profile=[(-ww*.78,.40),(-ww,.49),(-ww,top-.12),(-ww*.78,top),
                 (ww*.78,top),(ww,top-.12),(ww,.49),(ww*.78,.40)]
        verts.extend((xx,yy,zz) for xx,zz in profile)
    faces=[tuple(range(7,-1,-1)),tuple((len(stations)-1)*8+i for i in range(8))]
    for row in range(len(stations)-1):
        for k in range(8):
            faces.append((row*8+k,row*8+(k+1)%8,(row+1)*8+(k+1)%8,(row+1)*8+k))
    mesh=bpy.data.meshes.new(name+" tapered aerodynamic shell mesh")
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(paint)
    shell=bpy.data.objects.new(name+" tapered aerodynamic shell",mesh)
    bpy.context.collection.objects.link(shell)
    shell.parent=root
    bevel=shell.modifiers.new("Refined body edge highlights","BEVEL")
    bevel.width=.045
    bevel.segments=3
    shell.modifiers.new("Body weighted normals","WEIGHTED_NORMAL")
    parent(cube(name+" front bonnet",(0,.93,.84),(1.48,1.0,.18),paint,.13))
    parent(cube(name+" rear deck",(0,-1.12,.82),(1.5,.7,.18),paint,.1))
    parent(cube(name+" cockpit canopy",(0,-.05,1.02),(1.25,1.5,.42),glass,.24))
    parent(cube(name+" roof highlight",(0,-.06,1.245),(.72,.76,.035),accent,.06))
    parent(cube(name+" front splitter",(0,1.72,.42),(2.02,.20,.11),black,.04))
    parent(cube(name+" front wing",(0,1.53,.54),(2.2,.12,.10),accent,.035))
    parent(cube(name+" rear wing",(0,-1.72,.95),(2.12,.18,.12),accent,.045))
    parent(cube(name+" rear diffuser",(0,-1.55,.35),(1.55,.30,.12),black,.035))
    # Sculpted side pods, mirrors and aerodynamic details.
    for side in (-1,1):
        parent(cube(name+" side pod",(side*.78,-.05,.59),(.34,1.75,.30),paint,.13))
        parent(cube(name+" mirror stalk",(side*.66,.56,1.04),(.08,.34,.07),metal,.025))
        parent(cube(name+" mirror housing",(side*.69,.72,1.08),(.22,.20,.13),accent,.05))
        parent(cube(name+" front wing endplate",(side*1.0,1.53,.55),(.10,.20,.30),metal,.025))
        parent(cube(name+" rear wing endplate",(side*1.0,-1.70,.96),(.10,.20,.26),metal,.025))
    wheels=[]
    for x in (-.78,.78):
        for y in (-1.08,1.08):
            pivot=bpy.data.objects.new(name+" rotating wheel pivot",None)
            bpy.context.collection.objects.link(pivot)
            pivot.parent=root
            pivot.location=(x,y,.43)
            tyre=torus(name+" slick racing tyre",(0,0,0),.285,.105,rubber,(0,math.pi/2,0))
            tyre.parent=pivot
            tyre.location=(0,0,0)
            rim=cylinder(name+" forged alloy rim",(0,0,0),.205,.16,metal,(0,math.pi/2,0))
            rim.parent=pivot
            rim.location=(0,0,0)
            hub=cylinder(name+" coloured wheel hub",(0,0,0),.075,.19,accent,(0,math.pi/2,0),32)
            hub.parent=pivot
            hub.location=(0,0,0)
            wheels.append(pivot)
    for x in (-.56,.56):
        parent(cube(name+" LED headlamp",(x,1.56,.76),(.28,.08,.09),glass,.035))
        parent(cube(name+" rear lamp",(x,-1.59,.75),(.3,.07,.08),accent,.025))
    parent(cube(name+" side stripe",(0,.0,.895),(1.75,.16,.025),accent,.015))
    # Driver helmet, visible through the glass.
    parent(cylinder(name+" helmet",(0,.18,1.26),.22,.26,accent,(0,0,0),32))
    # Cockpit safety halo and a visible driver visor.
    parent(cube(name+" cockpit halo",(0,.02,1.34),(1.12,.10,.09),metal,.04))
    parent(cube(name+" driver visor",(0,.31,1.37),(.34,.06,.12),black,.035))
    return {"root":root,"start":start,"speed":speed,"lane":lane,"name":name,"wheels":wheels}

def main():
    a=args()
    preview=a.preview or not a.full
    width,height,fps,duration=(720,1280,24,12) if preview else (1080,1920,60,60)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
        for d in list(datablocks):
            if d.users==0: datablocks.remove(d)

    grass=material("Championship emerald",(.045,.19,.105),roughness=.88)
    grass2=material("Infield green",(.065,.25,.13),roughness=.9)
    asphalt=material("Fine asphalt",(.075,.09,.115),roughness=.94)
    edge=material("Track edge white",(.9,.91,.86),roughness=.65)
    yellow=material("Safety yellow",(1,.66,.08),metallic=.25)
    red=material("Race scarlet",(.78,.025,.035),metallic=.62,roughness=.24)
    blue=material("Race electric blue",(.015,.23,.85),metallic=.65,roughness=.23)
    gold=material("Race championship gold",(.95,.48,.035),metallic=.72,roughness=.22)
    white=material("Pearl racing white",(.88,.92,.97),metallic=.35,roughness=.25)
    black=material("Carbon rubber",(.012,.017,.022),roughness=.82)
    glass=material("Smoked sapphire glass",(.025,.12,.18),metallic=.55,roughness=.16)
    chrome=material("Machined alloy",(.42,.52,.6),metallic=.85,roughness=.2)
    lamp=material("LED glow",(1,.82,.42),emission=1.7)
    ink=material("Broadcast lettering",(.92,.95,.9),metallic=.15,emission=.2)

    cube("Endless infield",(0,0,-.42),(200,200,.7),grass)
    # Track has a raised kerb, asphalt road, painted lane and edge markings.
    ribbon("Three-lane asphalt oval",3.6,8.0,5.4,.015,asphalt)
    ribbon("Inner safety kerb",.82,5.22,.32,.055,red)
    ribbon("Outer safety kerb",6.38,10.78,.32,.055,white)
    line_loop("Inner white line",.98,5.38,.085,edge,.045)
    line_loop("Outer white line",6.22,10.62,.085,edge,.045)
    for lane_radius in (-1.65,0.0,1.65):
        line_loop("Painted racing lane",3.6+lane_radius,8.0+lane_radius,.09, yellow if lane_radius==0 else edge,.022)
    # Dashed lane markers on the two straights.
    for y in (-8.0,8.0):
        for x in (-1.8,-.6,.6,1.8):
            cube("Broken lane marker",(x,y,.105),(.62,.045,.018),edge,.012)
    # Start/finish line crosses all three lanes on the lower straight.
    for i in range(18):
        y=-2.55+i*.30
        tile=white if i%2==0 else black
        cube("Start finish checker",(3.6,y,.13),(.18,.29,.035),tile,.005)
    cube("Finish gantry left",(3.6,-3.0,1.15),(.35,.22,2.3),chrome,.08)
    cube("Finish gantry right",(3.6,3.0,1.15),(.35,.22,2.3),chrome,.08)
    cube("Finish gantry header",(3.6,0,2.2),(.4,6.2,.3),black,.1)
    text_obj("START / FINISH",(3.6,-.32,2.38),.25,ink,"Start finish signage")
    # Five illuminated start lights above the timing gantry.
    red_lamp=material("Start signal red",(1,.012,.018),emission=3.0)
    green_lamp=material("Start signal green",(.015,1,.12),emission=3.0)
    red_signals=[]
    for i in range(5):
        bulb=cylinder("Red start signal",(0,-1.0+i*.5,2.52),.13,.12,red_lamp,(0,0,0),32)
        red_signals.append(bulb)
    green_signal=cylinder("Green start signal",(0,1.9,2.52),.13,.12,green_lamp,(0,0,0),32)

    # Infield details: pit lane boxes, paddock, grandstands, lights and trees.
    for i in range(5):
        y=-2.0+i
        cube("Pit garage",(0,y,.08),(.72,.82,.32),chrome,.06)
        cube("Pit garage door",(0,y,.255),(.52,.035,.22),glass,.015)
    for x in (-6.9,6.9):
        for y in (-5.8,-2.8,0,2.8,5.8):
            cylinder("Floodlight mast",(x,y,2.1),.075,4.2,chrome,vertices=24)
            cylinder("Floodlight head",(x,y,4.25),.22,.18,lamp,vertices=24)
    for y in (-5.6,-3.4,3.4,5.6):
        for side in (-1,1):
            x=side*6.9
            cube("Spectator stand",(x,y,.2),(1.15,2.1,.42),blue if y>0 else red,.08)
            for row in range(3):
                for j in range(5):
                    cube("Crowd colour detail",(x+side*(row*.07),y-.72+j*.36,.48+row*.12),(.13,.13,.16),white if (j+row)%3==0 else yellow,.025)
    for x in (-7.1,7.1):
        for y in (-7,-4,-1,2,5,8):
            cylinder("Trackside tree trunk",(x,y,.45),.12,.9,chrome,vertices=16)
            bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=.72,radius2=.08,depth=1.55,location=(x,y,1.55))
            bpy.context.object.name="Stylized trackside pine"
            bpy.context.object.data.materials.append(grass2)

    cars=[
      car("SCARLET 07",red,white,glass,black,chrome,0.0,.29,-1.65),
      car("AZURE 21",blue,yellow,glass,black,chrome,2.08,.315,0.0),
      car("GOLDEN 33",gold,white,glass,black,chrome,4.16,.275,1.65),
    ]
    # Official race timeline: grid -> lights/countdown -> launch -> two-and-a-quarter laps -> chequered finish.
    start_delay=3.0
    launch_duration=.6
    race_duration=max(1.0,duration-start_delay-launch_duration-2.0)
    finish_fraction={"AZURE 21":.92,"SCARLET 07":.96,"GOLDEN 33":1.0}
    def visibility_window(obj,start_frame,end_frame):
        obj.hide_render=True
        obj.keyframe_insert(data_path="hide_render",frame=1)
        obj.hide_render=False
        obj.keyframe_insert(data_path="hide_render",frame=max(1,start_frame))
        obj.hide_render=True
        obj.keyframe_insert(data_path="hide_render",frame=max(start_frame+1,end_frame+1))
        action=obj.animation_data.action if obj.animation_data else None
        if action:
            for fc in action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation="CONSTANT"
    countdowns=[]
    for label in ("3","2","1"):
        ob=text_obj(label,(0,0,.72),2.8,ink,"Race countdown "+label)
        idx=int(label)
        visibility_window(ob,(3-idx)*fps+1,(4-idx)*fps)
        countdowns.append(ob)
    go=text_obj("GO!",(0,0,.72),2.2,green_lamp,"Race start GO")
    visibility_window(go,3*fps+1,4*fps)
    finish=text_obj("CHEQUERED FLAG",(0,0,.72),.9,ink,"Race finish banner")
    visibility_window(finish,(duration-2)*fps+1,duration*fps)
    winner=text_obj("AZURE 21 WINS",(0,-1.0,.72),.72,yellow,"Race winner banner")
    visibility_window(winner,(duration-1)*fps+1,duration*fps)
    def animate(scene):
        t=(scene.frame_current-1)/fps
        # Traffic-light sequence: red lights during countdown, green at launch.
        for bulb in red_signals:
            bulb.hide_render=t>=start_delay
        green_signal.hide_render=t<start_delay
        for c in cars:
            rx=3.6+c["lane"]
            ry=8.0+c["lane"]
            if t<start_delay:
                # Three cars wait side-by-side on the starting grid.
                c["root"].location=(-2.5, -ry, .02)
                c["root"].rotation_euler[2]=-math.pi/2
                continue
            launch=min(1.0,max(0.0,(t-start_delay)/launch_duration))
            smooth=launch*launch*(3-2*launch)
            if launch<1.0:
                c["root"].location=(-2.5*(1-smooth),-ry,.02)
                c["root"].rotation_euler[2]=-math.pi/2
            race_t=max(0.0,t-start_delay-launch_duration)
            finish_t=max(.1,race_duration*finish_fraction[c["name"]])
            progress=min(1.0,race_t/finish_t)
            # Exactly 2.25 laps: every car crosses the timing line at the finish.
            angle=-math.pi/2+(2.25*2*math.pi)*progress
            x=rx*math.cos(angle)
            y=ry*math.sin(angle)
            tangent=math.atan2(ry*math.cos(angle),-rx*math.sin(angle))
            c["root"].location=(x,y,.02)
            c["root"].rotation_euler[2]=tangent-math.pi/2
            for wheel in c["wheels"]:
                wheel.rotation_euler[0]=-race_t*c["speed"]*7.0
    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(animate)

    # Overhead broadcast labels and a clean cinematic vertical composition.
    text_obj("GRAND PRIX",(0,11.45,.12),.9,ink,"Grand Prix title")
    text_obj("THREE MACHINES  •  ONE FINISH LINE",(0,10.75,.12),.25,yellow,"Race subtitle")
    text_obj("OVERTAKE  •  ACCELERATE  •  RACE",(0,-11.45,.12),.27,ink,"Race footer")

    bpy.ops.object.camera_add(location=(0,0,36))
    cam=bpy.context.object
    cam.name="Vertical aerial broadcast camera"
    cam.data.type="ORTHO"
    cam.data.ortho_scale=27.0
    bpy.context.scene.camera=cam
    cam.rotation_euler=(0,0,0)

    bpy.ops.object.light_add(type="AREA",location=(0,0,23))
    key=bpy.context.object
    key.name="Large softbox"
    key.data.energy=6500 if preview else 9500
    key.data.shape="DISK"
    key.data.size=18
    bpy.ops.object.light_add(type="AREA",location=(-9,-4,13))
    fill=bpy.context.object
    fill.name="Cool stadium fill"
    fill.data.energy=2200
    fill.data.color=(.55,.72,1)
    fill.data.size=10

    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH" if preview else ("BLENDER_EEVEE_NEXT" if bpy.app.version>=(4,2,0) else "BLENDER_EEVEE")
    if preview:
        shade=scene.display.shading
        shade.light="STUDIO"
        shade.color_type="MATERIAL"
        shade.show_shadows=True
        shade.show_cavity=True
        shade.cavity_type="BOTH"
        shade.show_specular_highlight=True
        shade.background_type="WORLD"
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.resolution_percentage=100
    scene.render.fps=fps
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.film_transparent=False
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX" if bpy.app.version>=(3,0,0) else "Standard"
    scene.camera.data.lens=45
    scene.frame_start=1
    scene.frame_end=fps*duration
    scene.render.image_settings.color_depth="8"
    scene.render.filepath="//frame_"
    scene.render.threads_mode="FIXED"
    scene.render.threads=2 if preview else 4
    scene.render.image_settings.color_mode="RGB"
    scene.world.color=(.12,.12,.12)
    scene.render.image_settings.file_format="PNG"
    scene.render.filepath="//frame_"
    # Save scene source for reproducible local reruns.
    bpy.ops.wm.save_as_mainfile(filepath="grand_prix.blend")
    with tempfile.TemporaryDirectory(prefix="grand-prix-frames-") as tmp:
        scene.render.filepath=str(Path(tmp)/"frame_")
        bpy.ops.render.render(animation=True)
        cmd=["ffmpeg","-y","-v","error","-framerate",str(fps),"-i",str(Path(tmp)/"frame_%04d.png"),
             "-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",a.output]
        subprocess.run(cmd,check=True)
    print("Rendered",a.output,"at",width,"x",height,fps,"fps for",duration,"seconds")

if __name__=="__main__":
    main()
