"""Fixes from the strict independent review (29 October), applied after conveyor_detail.py.

A. Lab ceiling panels: lighting_pass.py set the added panels' location in their parent's space, so every added R&D
   and QA/QC panel sat 28 m west of its place, many of them hanging over the lawns. Each moves to its intended spot
   in the lab ceiling, with its fitting light; panels that had no light get one, and each lab's total light output is
   kept, so the tuned brightness holds while the light spreads evenly.
B. Floor markings: the lone dashed safety lanes and the single warehouse aisle stripes are removed (the client reads a
   lone stripe as an object on the floor); the chemical hall's paired walkway, which an earlier pass sank into the
   slab, sits on the floor finish.
C. 225 parts of factory light fittings piled at the site origin are removed.

Changed regions go to the scene's 'v9_strict_regions' for changed_frames.py --key v9_strict_regions.
"""
import bpy,re,json
from mathutils import Vector,Matrix

s=bpy.context.scene
# Runs once: a second run would move the corrected panels again.
if s.get('v9_strict_fixed'):raise RuntimeError('strict_review_fixes.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
VL=next(l for l in s.view_layers if l.use)
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def centre(o):lo,hi=bbox(o);return (lo+hi)/2
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
def hide(o):mark(*bbox(o));o.hide_render=True;o.hide_viewport=True
LABS={'research':((68,152),(-116,-74)),'quality':((90.5,129.5),(-46,-4))}
def lab_of(p):return next((k for k,((x0,x1),(y0,y1)) in LABS.items() if x0<p.x<x1 and y0<p.y<y1),None)

# A. Lab ceiling panels and their lights.
lights=[o for o in s.objects if o.type=='LIGHT' and o.name.startswith('V9 | Fixture light |')]
before={k:sum(o.data.energy for o in lights if k in o.name) for k in LABS}
moved=added=0
for p in [o for o in s.objects if o.name.startswith('V9 | Added recessed light panel')]:
 old=p.matrix_world.translation.copy();target=Vector((p.location.x,p.location.y,old.z));key=lab_of(target)
 if key is None:hide(p);continue
 lo,hi=bbox(p);mark(lo,hi);oldc=(lo+hi)/2
 delta=target-old;p.matrix_world=Matrix.Translation(delta)@p.matrix_world;mark(*bbox(p));moved+=1
 # Its light was placed under the panel's centre, which is not the panel's origin.
 own=[L for L in lights if (L.matrix_world.translation.xy-oldc.xy).length<.3 and abs(L.matrix_world.translation.z-lo.z)<.2]
 if own:
  for L in own:L.matrix_world=Matrix.Translation(Vector((delta.x,delta.y,0)))@L.matrix_world
 else:
  src=min((L for L in lights if key in L.name),key=lambda L:abs(L.data.size*L.data.size_y-(hi.x-lo.x)*(hi.y-lo.y)))
  L=src.copy();L.data=src.data.copy()
  for col in src.users_collection:col.objects.link(L)
  nlo,nhi=bbox(p);L.matrix_world=Matrix.Translation(Vector(((nlo.x+nhi.x)/2,(nlo.y+nhi.y)/2,nlo.z-.03)))
  L.data.size,L.data.size_y=max(nhi.x-nlo.x,.25),max(nhi.y-nlo.y,.25);lights.append(L);added+=1
# lighting_pass.py also built every added panel's light before the panel's position had updated, so those lights
# stood stacked under the template panel (86 in R&D, 43 in QA/QC): keep one light per spot.
spots={}
for L in list(lights):
 p=L.matrix_world.translation;key=(round(p.x,1),round(p.y,1),round(p.z,1))
 if key in spots:lights.remove(L);bpy.data.objects.remove(L)
 else:spots[key]=L
for k in LABS:
 now=[o for o in lights if k in o.name];after=sum(o.data.energy for o in now)
 for o in now:o.data.energy*=before[k]/after
# Spread evenly instead of piled under one panel, the same output over-lights the labs (R&D mean 181/255): retuned on
# probe frames to a mean of about 110-120/255 with clear shadows (the daylight and bounce fill stay as they were).
RETUNE={'research':.075,'quality':.1575}
for k,f in RETUNE.items():
 for o in [o for o in lights if k in o.name]:o.data.energy*=f
print('STRICT lab panels moved',moved,'lights added',added,'energy kept',{k:round(v) for k,v in before.items()},'then retuned',RETUNE,flush=True)

# B. Floor markings.
stripes=[o for o in s.objects if o.name.startswith(('Floor safety lane','Warehouse aisle stripe')) and not o.hide_render]
for o in stripes:hide(o)
def floor_top(x,y):
 # The first render-visible level surface under a point, ignoring the markings themselves.
 dg=VL.depsgraph;dg.update();o=Vector((x,y,4))
 for _ in range(12):
  ok,loc,n,i,ob,m=s.ray_cast(dg,o,Vector((0,0,-1)),distance=8)
  if not ok:return None
  oo=ob.original
  if not oo.hide_render and n.z>.9 and not oo.name.startswith(('V9 | Chemical walkway','Chemical pedestrian','Floor safety lane')):return loc.z
  o=loc-Vector((0,0,.0005))
walk=[o for o in s.objects if o.name.startswith('V9 | Chemical walkway edge line') and not o.hide_render]
for o in walk:
 lo,hi=bbox(o);c=(lo+hi)/2;fz=floor_top(c.x+.6,c.y)
 mark(lo,hi);o.matrix_world=Matrix.Translation(Vector((0,0,fz+.002-lo.z)))@o.matrix_world;mark(*bbox(o))
print('STRICT lone stripes removed',len(stripes),'walkway lines on the floor',len(walk),flush=True)

# C. Light-fitting parts dumped at the site origin.
dump=[o for o in s.objects if not o.hide_render and o.users_collection and o.users_collection[0].name=='V5 | Factory luminaires' and o.matrix_world.translation.length<6]
for o in dump:o.hide_render=True;o.hide_viewport=True
print('STRICT fittings at the origin removed',len(dump),flush=True)

s['v9_strict_regions']=json.dumps(regions);s['v9_strict_fixed']=True
