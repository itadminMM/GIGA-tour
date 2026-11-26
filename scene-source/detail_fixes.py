"""Detail fixes from the client's review, applied after lighting_pass.py.

- R&D: removes the three free-standing display screens that stand alone in the open lab floor.
- Fire equipment cabinets hung on their nearest wall (they stood 2-3 m out from the walls, above the floor).
- Control room: desk phones moved clear of the monitors they cut into; monitor housings get a dark graphite finish
  (their pale backs read as blank screens).
- Factory entrances read as open roller-shutter doors (coil housing at the head, guide rails on both jambs) instead of
  bare holes; the administration sliding doors stand open beside the opening instead of being absent.
"""
import bpy,math,bmesh
from mathutils import Vector,Matrix

s=bpy.context.scene
# Runs once on a file that has not had it: a second run would find the cabinets already against their walls.
if bpy.data.collections.get('V9 | Detail fittings'):raise RuntimeError('detail_fixes.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
VL=next(l for l in s.view_layers if l.use)
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def centre(o):lo,hi=bbox(o);return (lo+hi)/2
def hide(o):o.hide_render=True;o.hide_viewport=True
def depsgraph():d=VL.depsgraph;d.update();return d
def move(o,v):o.matrix_world=Matrix.Translation(v)@o.matrix_world

# 1. Free-standing R&D screens and everything mounted with them.
screens=[bpy.data.objects.get(f'LCD bezel.{i:03d}') for i in (85,86,87)]
gone=[]
for sc in [x for x in screens if x]:
 c=centre(sc)
 for o in s.objects:
  if o.hide_render:continue
  q=centre(o)
  if abs(q.x-c.x)<.9 and abs(q.y-c.y)<.5 and q.z<c.z+.8 and max(o.dimensions)<2.5:hide(o);gone.append(o.name)
print('DETAIL free-standing screens removed',len(gone),flush=True)

def mat(name,rgb,metal=0,rough=.5):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF']
 p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
steel=mat('V9 galvanised steel',(.5,.52,.53),.8,.42)
detail=bpy.data.collections.get('V9 | Detail fittings') or bpy.data.collections.new('V9 | Detail fittings')
if detail.name not in s.collection.children:s.collection.children.link(detail)
for o in list(detail.objects):bpy.data.objects.remove(o)
def box(name,c,d,m,col=detail):
 me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);col.objects.link(o);o.location=c;o.scale=d;me.materials.append(m);return o
def label(name,text,c,size,m,facing_y):
 cu=bpy.data.curves.new(name,'FONT');cu.body=text;cu.size=size;cu.align_x='CENTER';cu.align_y='CENTER';cu.materials.append(m)
 o=bpy.data.objects.new(name,cu);detail.objects.link(o);o.location=c;o.rotation_euler=(math.pi/2,0,0 if facing_y<0 else math.pi);return o

# 2. Fire cabinets: back flush against the wall behind them (they stood 2.6 m out on the floor), with a door, vision
#    panel, handle and label so they read as hose-reel cabinets rather than red blocks. Where glazing is behind one, it
#    slides along to the nearest solid wall.
dg=depsgraph();hung=0
glass=mat('V9 cabinet vision glass',(.03,.035,.04),0,.08)
white=mat('V9 safety label white',(.85,.85,.82),0,.5)
seam=mat('V9 cabinet door seam',(.05,.01,.01),0,.6)
def solid_wall(obj):n=obj.name.lower();return 'wall' in n and not any(k in n for k in ('glazing','glass','window','curtain'))
for cab in [o for o in s.objects if o.name.startswith('Fire equipment cabinet') and not o.hide_render]:
 lo,hi=bbox(cab);c=(lo+hi)/2;half=(hi.y-lo.y)/2;pick=None
 for dx in (0,-1,1,-2,2,-3,3,-4,4):
  hits=[s.ray_cast(dg,Vector((c.x+dx+sx,lo.y-.01,z)),Vector((0,-1,0)),distance=6) for sx in (-.3,.3) for z in (lo.z+.1,hi.z-.1)]
  if all(h[0] and solid_wall(h[4]) for h in hits) and max(h[1].y for h in hits)-min(h[1].y for h in hits)<.05:
   pick=(dx,max(h[1].y for h in hits));break
 if not pick:print('DETAIL no wall for',cab.name,flush=True);continue
 move(cab,Vector((pick[0],pick[1]+.003-lo.y,0)));lo,hi=bbox(cab);c=(lo+hi)/2;fy=hi.y
 box(f'V9 | {cab.name} door seam',(c.x,fy+.002,c.z),(hi.x-lo.x-.06,.004,hi.z-lo.z-.06),seam)
 box(f'V9 | {cab.name} door',(c.x,fy+.006,c.z),(hi.x-lo.x-.08,.006,hi.z-lo.z-.08),cab.active_material)
 box(f'V9 | {cab.name} vision panel',(c.x,fy+.011,c.z+.18),(hi.x-lo.x-.24,.004,.42),glass)
 box(f'V9 | {cab.name} handle',(hi.x-.09,fy+.03,c.z-.05),(.025,.03,.16),steel)
 label(f'V9 | {cab.name} label','FIRE HOSE REEL',(c.x,fy+.012,c.z-.33),.075,white,1)
 hung+=1
print('DETAIL fire cabinets hung on walls',hung,flush=True)

# 2b. Chemical-hall emergency stations stood 0.5 m above the floor in open floor, 5 m from any wall: mount each on a
#     floor-standing galvanised post frame with a base plate.
stood=0
for st in [o for o in s.objects if o.name.startswith('Wall emergency station') and not o.hide_render]:
 lo,hi=bbox(st);c=(lo+hi)/2
 ok,loc,n,i,obj,m=s.ray_cast(dg,Vector((c.x,c.y,lo.z-.01)),Vector((0,0,-1)),distance=5)
 if not ok or lo.z-loc.z<.05:continue
 fl=loc.z;back=hi.y+.035
 for sx in (-.24,.24):box(f'V9 | {st.name} post',(c.x+sx,back,(fl+hi.z+.25)/2),(.06,.06,hi.z+.25-fl),steel)
 box(f'V9 | {st.name} back rail',(c.x,back,lo.z+.04),(.56,.04,.05),steel)
 box(f'V9 | {st.name} base plate',(c.x,back-.05,fl+.008),(.7,.42,.016),steel)
 stood+=1
print('DETAIL emergency stations on stands',stood,flush=True)

# 3. Control room. Every desk is one instanced office set with its own desk phone, and the operator monitors added
#    later stand where that phone was, so the phone cut through a monitor at every desk. Move the phone (and the
#    speakerphone) on the shared set to the nearest spot that is clear at all desks.
lib=bpy.data.collections.get('LIBRARY | office')
insts=[o for o in s.objects if lib and o.instance_type=='COLLECTION' and o.instance_collection==lib and not o.hide_render]
def corners(lo,hi):return [Vector((x,y,z)) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z)]
def wbox(M,lo,hi):pts=[M@p for p in corners(lo,hi)];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def overlap(a,b,m=.015):return all(a[0][i]<b[1][i]+m and b[0][i]<a[1][i]+m for i in range(3))
near={}
for inst in insts:
 t=inst.matrix_world.translation
 near[inst.name]=[bbox(o) for o in s.objects if o.type=='MESH' and not o.hide_render and o.instance_type=='NONE' and max(o.dimensions)<3.5
  and (centre(o).xy-t.xy).length<2.2 and abs(centre(o).z-t.z)<2.5 and o.name not in lib.all_objects]
moved=0
for name in ('YealinkT58Pro','Yealink CP700 speakerphone'):
 ph=bpy.data.objects.get(name)
 if not ph or not insts:continue
 lo,hi=bbox(ph)
 others=[bbox(o) for o in lib.all_objects if o.type=='MESH' and o is not ph and not o.name.startswith('office_manager_desk') and bbox(o)[1].z>lo.z+.01]
 best=None
 for dy in [i*.05 for i in range(15)]:
  for dx in (0,-.1,.1,-.2,-.3):
   sh=Vector((dx,dy,0));l2,h2=lo+sh,hi+sh
   if h2.y>.78 or l2.x<-1.12 or h2.x>1.12:continue
   if any(overlap((l2,h2),b) for b in others):continue
   if any(overlap(wbox(i.matrix_world,l2,h2),b) for i in insts for b in near[i.name]):continue
   best=sh;break
  if best is not None:break
 if best is None:print('DETAIL no clear spot for',name,flush=True);continue
 if best.length>0:move(ph,best);moved+=1
 print('DETAIL',name,'moved by',tuple(round(v,2) for v in best),flush=True)
print('DETAIL desk phones moved clear of monitors',moved,flush=True)
# The mesh-backed task chairs were almost see-through, so from behind a chair the monitor showed through it like a clear
# glass screen. A denser weave keeps a hint of the mesh.
cm=bpy.data.materials.get('ikea_markus_mat.001')
if cm and not cm.get('v9_denser'):
 nt=cm.node_tree;bsdf=nt.nodes['Principled BSDF'];src=bsdf.inputs['Alpha'].links[0].from_socket if bsdf.inputs['Alpha'].links else None
 if src:
  mx=nt.nodes.new('ShaderNodeMath');mx.operation='MULTIPLY_ADD';mx.inputs[1].default_value=.18;mx.inputs[2].default_value=.82
  nt.links.new(src,mx.inputs[0]);nt.links.new(mx.outputs[0],bsdf.inputs['Alpha']);cm['v9_denser']=True
graphite=bpy.data.materials.new('V9 monitor housing graphite');graphite.use_nodes=True
gp=graphite.node_tree.nodes['Principled BSDF'];gp.inputs['Base Color'].default_value=(.018,.019,.021,1);gp.inputs['Roughness'].default_value=.38
for o in s.objects:
 if o.name.startswith('LCD bezel') and not o.hide_render:
  for sl in o.material_slots:sl.link='OBJECT';sl.material=graphite

# 4. Open roller shutters at the factory entrances: coil housing above the opening and guide rails at the jambs.
steel=bpy.data.materials.new('V9 shutter steel');steel.use_nodes=True
sp=steel.node_tree.nodes['Principled BSDF'];sp.inputs['Base Color'].default_value=(.42,.45,.47,1);sp.inputs['Metallic'].default_value=.7;sp.inputs['Roughness'].default_value=.45
col=bpy.data.collections.get('V9 | Entrance doors') or bpy.data.collections.new('V9 | Entrance doors')
if col.name not in s.collection.children:s.collection.children.link(col)
for o in list(col.objects):bpy.data.objects.remove(o)
def sbox(name,c,d):
 me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);col.objects.link(o);o.location=c;o.scale=d;me.materials.append(steel);return o
def coil(name,c,length,r):
 me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=32,radius1=r,radius2=r,depth=length)
 bm.to_mesh(me);bm.free();o=bpy.data.objects.new(name,me);col.objects.link(o);o.location=c;o.rotation_euler.y=math.pi/2;me.materials.append(steel)
 for f in me.polygons:f.use_smooth=True
 return o
# (centre x, front wall y, opening width, head z, floor z); all these entrances face -y with the hall at +y.
PORTALS={'chemical':(38,87.0,7.0,7.0,1.0),'research':(141,-116.0,4.2,5.2,1.0),'quality':(126,-46.0,3.0,5.2,1.0),
 'mechanical':(-63,-26.0,7.0,7.0,1.0),'warehouse':(-69,-137.5,7.0,7.0,1.0)}
dg=depsgraph()
def wall_face(x,y,z):
 """Inner face of the front wall at (x, z): the first surface met looking back out from 1.5 m inside the hall."""
 ok,loc,n,i,obj,m=s.ray_cast(dg,Vector((x,y+1.5,z)),Vector((0,-1,0)),distance=2.5)
 return loc.y if ok else y+.45
for key,(x,y,w,head,fl) in PORTALS.items():
 hood=wall_face(x,y,head+.36)+.345
 coil(f'V9 | {key} shutter coil',(x,hood-.02,head+.32),w+.3,.3)
 sbox(f'V9 | {key} shutter hood',(x,hood,head+.36),(w+.4,.68,.7))
 for side in (-1,1):
  gx=x+side*(w/2+.06)
  sbox(f'V9 | {key} shutter guide',(gx,wall_face(gx,y,(fl+head)/2)+.075,(fl+head)/2+.15),(.12,.14,head-fl+.3))
print('DETAIL roller shutters fitted',len(PORTALS),flush=True)
# Administration: the automatic sliding doors stand open, parked beside the opening.
for o in s.objects:
 if o.name.startswith('LIVE | automatic entrance door'):
  o.hide_render=False;o.hide_viewport=False
  lo,hi=bbox(o);c=(lo+hi)/2;side=-1 if c.x<35 else 1
  if not o.get('v9_parked'):move(o,Vector((side*(hi.x-lo.x+.05),.12,0)));o['v9_parked']=True
print('DETAIL admin doors parked open',flush=True)

# 5. Administration atrium: the glass balustrade on each upper floor stopped at the stair landing, leaving the slab edge
#    beside the stairwell open over a 6 m drop (it showed as an unfinished opening at the edge of the control room).
#    Continue the same balustrade along both slab edges and the open sides of each floor landing.
def span(src,a,b,axis,at):
 """Copy src (a rail running along y), stretched to run from a to b along axis, on the line where the other axis = at."""
 lo,hi=bbox(src);oc=(lo+hi)/2;k=(b-a)/(hi.y-lo.y)
 R=Matrix.Identity(4) if axis=='y' else Matrix.Rotation(math.pi/2,4,'Z')
 nc=Vector((at,(a+b)/2,oc.z)) if axis=='y' else Vector(((a+b)/2,at,oc.z))
 o=src.copy();detail.objects.link(o);o.name=f'V9 | {src.name} extension'
 o.matrix_world=Matrix.Translation(nc)@R@Matrix.Diagonal((1,k,1,1))@Matrix.Translation(-oc)@src.matrix_world;return o
added=0
for suffix in ('','.002'):
 g=bpy.data.objects.get('ADMIN | atrium glass balustrade'+suffix);r=bpy.data.objects.get('ADMIN | atrium rail'+suffix)
 if not g or not r:continue
 for src in (g,r):
  for x in (27.0,43.0):span(src,-159.5,-140.0,'y',x);added+=1
  for a,b in ((27.0,29.45),(32.55,37.45),(40.55,43.0)):span(src,a,b,'x',-159.5);added+=1
print('DETAIL atrium balustrade segments added',added,flush=True)

# 6. Floating lettering. The rest of the R&D seven-segment readout and its caption hung in mid-air under the ceiling;
#    the two administration floor signs were letters alone, a metre below the slab. The readout goes; the signs get a
#    panel and two suspension rods to the slab above.
gone=0
for o in s.objects:
 if not o.hide_render and (o.name.startswith('V4 | changing laboratory numeral') or o.name=='SAMPLE CYCLE'):hide(o);gone+=1
print('DETAIL floating readout parts removed',gone,flush=True)
dg=depsgraph();hungs=0
for name,panel_rgb in (('00  /  RECEPTION & VISITOR CENTRE',(.82,.84,.82)),('PLANT OPERATIONS & PLANNING',(.01,.12,.19))):
 t=bpy.data.objects.get(name)
 if not t or t.hide_render:continue
 lo,hi=bbox(t);c=(lo+hi)/2;nrm=(t.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
 w,h=hi.x-lo.x+.5,hi.z-lo.z+.24;pc=c-nrm*.03
 box(f'V9 | {name} sign panel',pc,(w,.03,h),mat(f'V9 sign panel {"light" if panel_rgb[0]>.5 else "petrol"}',panel_rgb,0,.45))
 top=pc.z+h/2
 for sx in (-w/2+.3,w/2-.3):
  ok,loc,n,i,obj,m=s.ray_cast(dg,Vector((pc.x+sx,pc.y,top+.01)),Vector((0,0,1)),distance=4)
  if ok:box(f'V9 | {name} sign rod',(pc.x+sx,pc.y,(top+loc.z)/2),(.014,.014,loc.z-top),steel)
 hungs+=1
print('DETAIL hanging signs mounted',hungs,flush=True)

# 7. Mechanical hall: each machine's upper maintenance step ran straight through its operator panel.
cut=0
for o in s.objects:
 if not o.hide_render and o.name.startswith('MP-') and o.name.endswith('maintenance step.001'):
  panel=bpy.data.objects.get(o.name.split(' ')[0]+' operator panel')
  if panel:
   a,b=bbox(o),bbox(panel)
   if all(a[0][i]<b[1][i] and b[0][i]<a[1][i] for i in range(3)):hide(o);cut+=1
print('DETAIL maintenance steps clear of operator panels',cut,flush=True)
