"""Run with Blender -b --factory-startup -P work/LIFE/verify.py after publishing."""
import math
import sys
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"core"),str(ROOT/"work"/"LIFE")]
import check
from build import min_cam_path_dist

bpy.ops.wm.read_factory_settings(use_empty=True)
for module in ("LIFE","STREET_PROPS","LIGHT"):
    col,_=check.link(module,str(ROOT/"publish"/(module+".blend")))
    bpy.context.scene.collection.children.link(col)

def track(obj):
    ad=obj.animation_data
    curves={}
    if ad and ad.action:
        curves={(c.data_path,c.array_index):c.evaluate
                for c in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves}
    def axis(path,idx):
        constant=getattr(obj,path)[idx]
        return curves.get((path,idx),lambda f:constant)
    x,y,a=axis("location",0),axis("location",1),axis("rotation_euler",2)
    return lambda f:(x(f),y(f),a(f))

people={o.name:track(o) for o in bpy.data.objects
        if o.name.startswith(("LIFE_ped_","LIFE_vendor_")) and o.name.endswith("_root")
        and not o.name.endswith("_umb_root")}
assert len(people)>40
nearest=min((min_cam_path_dist(*path(f)[:2]),n,f)
            for n,path in people.items() for f in range(1,1801))
print("Walk clearance across 1,800 frames:",len(people),"people, min",nearest,flush=True)
assert nearest[0]>=1.15
drivers=[]
for group in (bpy.data.objects,bpy.data.meshes,bpy.data.materials,bpy.data.lights,
              bpy.data.node_groups,bpy.data.curves,bpy.data.shape_keys):
    for item in group:
        for block in (item,getattr(item,"node_tree",None)):
            ad=getattr(block,"animation_data",None)
            if ad and ad.drivers:
                drivers.append((item.name,len(ad.drivers)))
print("Animation drivers:",drivers)
assert not drivers
for m in bpy.data.materials:
    if m.name.startswith("LIFE_vol_steam"):
        vol=next(n for n in m.node_tree.nodes if n.type=="PRINCIPLED_VOLUME")
        assert vol.inputs["Emission Strength"].default_value==0
        assert abs(vol.inputs["Anisotropy"].default_value-.74)<.001
roots={tag:bpy.data.objects["STREET_PROPS_taxi_"+tag+"_root"] for tag in
       ("hero_A","hero_B","corridor_C","bg_D","left_3")}
lights=[o for o in bpy.data.objects if o.type=="LIGHT" and o.parent in roots.values()]
assert len(lights)==6
for o in lights:
    assert not o.visible_camera
    assert o.data.energy==(24 if o.data.type=="AREA" else 45)
    print(o.name,o.data.energy,o.data.type,o.parent.name)
assert not [o for o in bpy.data.objects if "Refl_TaxiBrake" in o.name]
paths={name:track(o) for name,o in roots.items()}
for frame,name,expected in ((385,"hero_A",(1.15,5.75,204)),(1060,"hero_B",(1.35,8.45,0)),
                            (1150,"corridor_C",(7.2,6.55,-2.5)),(1260,"bg_D",(12.2,5.75,180))):
    x,y,a=paths[name](frame)
    print(frame,name,x,y,math.degrees(a))
    assert math.dist((x,y,math.degrees(a)),expected)<.0001
assert paths["corridor_C"](1230)[0]>48
def rect(p,w,h):
    x,y,a=p
    c,s=math.cos(a),math.sin(a)
    return ((x,y),((c,s),(-s,c)),(w,h))

def intersects(r1,r2):
    def dot(a,b):
        return a[0]*b[0]+a[1]*b[1]
    for axis in r1[1]+r2[1]:
        span=sum(abs(dot(v,axis))*length for r in (r1,r2) for v,length in zip(r[1],r[2]))
        if abs(dot(r1[0],axis)-dot(r2[0],axis))>=span:
            return False
    return True

hits={}
for f in range(1,1801):
    rects={n:rect(fn(f),2.31,.887) for n,fn in paths.items()}
    for n,w,h in (("minibus",3.525,1.055),("hk_bus",5.58,1.20)):
        obj=bpy.data.objects["STREET_PROPS_"+n+"_root"]
        rects[n]=rect((*obj.location.xy,obj.rotation_euler.z),w,h*obj.scale.y)
    for i,(key,r) in enumerate(rects.items()):
        for other in list(rects)[i+1:]:
            if intersects(r,rects[other]):
                hits.setdefault((key,other),[]).append(f)
print("Vehicle bounding box overlaps:",[(k,min(v),max(v)) for k,v in hits.items()])
assert not hits
print("Motion checks PASS")
