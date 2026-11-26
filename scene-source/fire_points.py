"""Fire points and meeting furniture (client review, 28 October), applied after warehouse_fibc.py.

- Fire points: each department has four to five, all fixed to a wall. The chemical hall had twelve emergency
  stations standing on posts 6 m out from its side walls; three now hang on the side walls beside its two
  front-wall cabinets and the rest are removed. R&D, mechanical and the warehouse get cabinets on their side and rear
  walls (five each), QA/QC on its side walls (four). Each unit is set against the first solid wall a ray finds,
  moved along the wall if a column is in the way.
- Meeting suites: the conference furniture kit was placed at 1.25x (ground-floor visitor suite) and 1.5x
  (second-floor executive suite); both return to 1.0 on their floors. realism_fixes.py had resized one keyboard and
  one cup inside the kit instead; that is undone.

Changed regions go to the scene's 'v9_fire_regions' for changed_frames.py --key v9_fire_regions.
"""
import bpy,math,re,json
from mathutils import Vector,Matrix

s=bpy.context.scene
# Runs once: a second run would move cabinets that are already on their walls.
if s.get('v9_fire_points'):raise RuntimeError('fire_points.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
VL=next(l for l in s.view_layers if l.use)
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def union(objs):
 bs=[bbox(o) for o in objs];return Vector([min(b[0][i] for b in bs) for i in range(3)]),Vector([max(b[1][i] for b in bs) for i in range(3)])
def centre(o):lo,hi=bbox(o);return (lo+hi)/2
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
def hide(o):mark(*bbox(o));o.hide_render=True;o.hide_viewport=True
def solid_wall(o):n=o.name.lower();return 'wall' in n and not any(k in n for k in ('glazing','glass','window','curtain'))
def wall_hit(p,d):
 dg=VL.depsgraph;dg.update();o=p.copy()
 for _ in range(12):
  ok,loc,n,i,ob,m=s.ray_cast(dg,o,d,distance=30)
  if not ok:return None,None
  oo=ob.original
  if oo.hide_render:o=loc+d*.002;continue
  return (loc,oo) if solid_wall(oo) else (None,oo)
 return None,None
def mount(group,facing,p,d,along):
 # Turn the group so it faces into the room (-d), then set its back against the wall the ray finds from p along d.
 for tries in range(8):
  q=p+along*(1.5*((tries+1)//2)*(1 if tries%2 else -1))
  hit,ob=wall_hit(q,d)
  if hit is not None:break
 else:
  print('FIRE no clear wall near',tuple(round(v,1) for v in p),flush=True);return False
 lo,hi=union(group);c=(lo+hi)/2
 a=math.atan2(-d.y,-d.x)-math.atan2(facing.y,facing.x)
 R=Matrix.Translation(c)@Matrix.Rotation(a,4,'Z')@Matrix.Translation(-c)
 for o in group:mark(*bbox(o));o.matrix_world=R@o.matrix_world
 lo,hi=union(group);c=(lo+hi)/2
 back=max(Vector((x,y,0)).dot(d) for x in (lo.x,hi.x) for y in (lo.y,hi.y))
 shift=Vector((hit.x,hit.y,0))-Vector((c.x,c.y,0));shift=d*(Vector((hit.x,hit.y,0)).dot(d)-back-.005)+(shift-d*shift.dot(d))
 shift.z=p.z-c.z   # the unit's centre goes to the requested height (another floor for the office building)
 for o in group:o.matrix_world=Matrix.Translation(shift)@o.matrix_world;mark(*bbox(o))
 return True
def group_of(base,radius=.8):
 # The unit and its own parts only: copies of the parts made for other walls carry the same name prefix.
 c=centre(base)
 return [base]+[o for o in s.objects if o is not base and not o.hide_render and o.type in('MESH','FONT','CURVE') and (centre(o).xy-c.xy).length<radius and abs(centre(o).z-c.z)<1 and (o.name.startswith('V9 | '+base.name+' ') or (o.type=='FONT' and o.data.body.strip()=='FIRE'))]
def place_copy(g,facing,p,d,along):
 # Mount a copy of the unit; a copy with no clear wall is deleted rather than left on top of its source.
 grp=copy_group(g)
 if mount(grp,facing,p,d,along):return True
 for o in grp:bpy.data.objects.remove(o)
 return False
X,Y=Vector((1,0,0)),Vector((0,1,0))

# 1. Chemical hall: three stations on the side walls, the other nine (and every post, rail and base plate) removed.
stations=sorted([o for o in s.objects if re.match(r'Wall emergency station(\.\d+)?$',o.name) and not o.hide_render],key=lambda o:(centre(o).x,centre(o).y))
for o in [o for o in s.objects if o.name.startswith('V9 | Wall emergency station') and not o.hide_render]:hide(o)
keep={}
for target,(x,y,d) in zip(('left 125','left 170','right 150'),((40,125,-X),(40,170,-X),(120,150,X))):
 st=min((o for o in stations if o not in keep.values()),key=lambda o:(centre(o).xy-Vector((x,y))).length);keep[target]=st
 g=group_of(st);z=centre(st).z
 mount(g,-Y,Vector((x,y,z)),d,Y)
for st in stations:
 if st not in keep.values():
  for o in group_of(st):hide(o)
print('FIRE chemical stations on walls',len(keep),'removed',len(stations)-len(keep),flush=True)

# 2. More wall cabinets in the other factory halls, copied from each hall's front-wall cabinet.
def copy_group(group):
 out=[]
 for o in group:
  n=o.copy()
  if o.data is not None and o.type=='FONT':n.data=o.data.copy()
  for col in o.users_collection:
   if n.name not in col.objects:col.objects.link(n)
  out.append(n)
 return out
HALLS={'research':(((68,152),(-116,-74)),[((75,-95),-X,Y),((145,-95),X,Y),((110,-80),Y,X)]),
 'quality':(((90.5,129.5),(-46,-4)),[((97,-25),-X,Y),((123,-25),X,Y)]),
 'mechanical':(((-149.5,-10.5),(-26,86)),[((-142,30),-X,Y),((-18,30),X,Y),((-80,79),Y,X)]),
 'warehouse':(((-151.5,-12.5),(-137.5,-52.5)),[((-144,-95),-X,Y),((-20,-95),X,Y),((-82,-60),Y,X)])}
for hall,(((x0,x1),(y0,y1)),spots) in HALLS.items():
 src=next(o for o in s.objects if re.match(r'Fire equipment cabinet(\.\d+)?$',o.name) and not o.hide_render and x0<centre(o).x<x1 and y0-1<centre(o).y<y1)
 g=group_of(src);z=centre(src).z;n=0
 for (x,y),d,along in spots:
  if place_copy(g,Y,Vector((x,y,z)),d,along):n+=1
 print('FIRE',hall,'wall cabinets added',n,flush=True)

# 2b. Operations & People had none: four cabinets on the solid walls of the operations control floor (7.05 m), at the
# same height above that floor as in the halls; glazed walls are skipped.
def admin_fire_points():
 src=next(o for o in s.objects if re.match(r'Fire equipment cabinet(\.\d+)?$',o.name) and not o.hide_render and 68<centre(o).x<152 and -117<centre(o).y<-74)
 g=group_of(src);hall_floor=.96;z=centre(src).z-hall_floor+7.05;n=0
 for (x,y),d,along in (((10,-150),Y,X),((40,-150),Y,X),((60,-160),X,Y),((-2,-160),-X,Y),((25,-165),-Y,X),((0,-150),Y,X),((55,-150),Y,X),((25,-150),Y,X)):
  if n>=4:break
  if place_copy(g,Y,Vector((x,y,z)),d,along):n+=1
 print('FIRE operations & people wall cabinets added',n,flush=True)
admin_fire_points()

# 3. Meeting suites at real size, standing on their floors; the keyboard and cup inside the kit back as modelled.
def floor_at(x,y,z):
 dg=VL.depsgraph;dg.update();o=Vector((x,y,z))
 for _ in range(12):
  ok,loc,n,i,ob,m=s.ray_cast(dg,o,Vector((0,0,-1)),distance=5)
  if not ok:return None
  if not ob.original.hide_render and re.search(r'(?i)floor|carpet|slab',ob.original.name):return loc.z
  o=loc-Vector((0,0,.001))
conf=bpy.data.collections.get('LIBRARY | conference')
for name in ('keyboard.003','coffee_cup.002'):
 o=bpy.data.objects.get(name)
 if o and conf and o.name in conf.objects and abs(o.scale.x-1)>.01:
  lo,hi=bbox(o);P=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z));k=1/o.scale.x
  o.matrix_world=Matrix.Translation(P)@Matrix.Diagonal((k,k,k,1))@Matrix.Translation(-P)@o.matrix_world
for I in [o for o in s.objects if o.instance_type=='COLLECTION' and o.instance_collection==conf and abs(o.scale.x-1)>.01]:
 O=I.matrix_world.translation.copy();mark(O-Vector((5,5,0)),O+Vector((5,5,3)))
 fz=max((z for z in (floor_at(O.x+dx,O.y+dy,O.z+.6) for dx in (-1.5,1.5) for dy in (-1.5,1.5)) if z is not None),default=O.z)
 I.scale=(1,1,1);I.location.z+=fz-O.z
 print('FIRE meeting suite at real size',I.name,flush=True)

s['v9_fire_regions']=json.dumps(regions);s['v9_fire_points']=True
