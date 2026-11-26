"""Placeholder fixes from the strict realism review (28 October), applied after signage_fixes.py.

- Warehouse docks: the nine blank 'truck cab' blocks (with a windscreen pane) that sat on the dock plates are removed;
  the three detailed lorries already backed onto docks remain.
- Forklift loads: the plain light-blue blocks become stretch-wrapped cartons like the racked loads.
- R&D and QA/QC: the lone yellow traffic stripes on the lab floors are removed (labs have no forklift lanes).
- R&D microscopes: the black rod on a plinth becomes a compound microscope (base, arm, stage, focus knobs, nosepiece
  with objectives, head and angled eyepieces), facing the stool side of the bench.
- R&D fume enclosures: the white box with a window becomes a fume hood (base cabinet, worktop, side panels, baffle,
  lit chamber, raised glass sash with handle, top plenum and an exhaust duct to the ceiling).

Every changed region is added to the scene's 'v9_scale_regions' for changed_frames.py.
"""
import bpy,math,re,json,bmesh
from mathutils import Vector,Matrix

s=bpy.context.scene
# Runs once: a second run would find the placeholders already gone and build the replacements twice.
if s.get('v9_realism_fixed'):raise RuntimeError('realism_fixes.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
VL=next(l for l in s.view_layers if l.use)
regions=json.loads(s.get('v9_scale_regions','[]'))
col=bpy.data.collections.new('V9 | Realism fittings');s.collection.children.link(col)
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def centre(o):lo,hi=bbox(o);return (lo+hi)/2
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
def hide(o):mark(*bbox(o));o.hide_render=True;o.hide_viewport=True
def mat(name,rgb,metal=0,rough=.5,emit=0,transmit=0):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF']
 p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if emit:p.inputs['Emission Color'].default_value=(*rgb,1);p.inputs['Emission Strength'].default_value=emit
 if transmit:p.inputs['Transmission Weight'].default_value=transmit;p.inputs['IOR'].default_value=1.5
 return m
enamel=mat('V9 instrument enamel',(.86,.87,.86),0,.35);black=mat('V9 instrument black',(.02,.02,.022),0,.4)
chrome=mat('V9 instrument chrome',(.8,.8,.8),1,.18);steel=mat('V9 galvanised steel',(.5,.52,.53),.8,.42)
epoxy=mat('V9 fume hood worktop',(.08,.085,.09),0,.3);baffle=mat('V9 fume hood baffle',(.62,.64,.64),0,.5)
lamp=mat('V9 fume hood lamp',(1,.93,.82),0,.5,emit=6);glass=mat('V9 sash glass',(.9,.95,.95),0,.03,transmit=1)
seam=mat('V9 cabinet door seam',(.04,.045,.05),0,.6)
def place(o,M):o.matrix_world=M;col.objects.link(o) if o.name not in col.objects else None
def box(name,M,size,m):
 me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.to_mesh(me);bm.free();me.materials.append(m)
 o=bpy.data.objects.new(name,me);col.objects.link(o);o.matrix_world=M@Matrix.Diagonal((*size,1));return o
def cyl(name,M,r,depth,m,seg=24):
 me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=depth);bm.to_mesh(me);bm.free();me.materials.append(m)
 o=bpy.data.objects.new(name,me);col.objects.link(o);o.matrix_world=M;return o
def frame(origin,fwd):
 # Local frame: x to the right, y towards the user, z up.
 f=Vector((fwd.x,fwd.y,0)).normalized();r=f.cross(Vector((0,0,1)));M=Matrix.Identity(4)
 for i,v in enumerate((r,f,Vector((0,0,1)))):M[0][i],M[1][i],M[2][i]=v
 M.translation=origin;return M
T=Matrix.Translation
def rot_x(a):return Matrix.Rotation(a,4,'X')
def rot_y(a):return Matrix.Rotation(a,4,'Y')
def floor_at(x,y,z):
 dg=VL.depsgraph;dg.update();o=Vector((x,y,z))
 for _ in range(12):
  ok,loc,n,i,obj,m=s.ray_cast(dg,o,Vector((0,0,-1)),distance=8)
  if not ok:return None
  if not obj.original.hide_render and re.search(r'(?i)floor|carpet|slab',obj.original.name):return loc.z
  o=loc-Vector((0,0,.001))

# 1. Warehouse docks: blank truck-cab blocks and their windscreen panes.
cabs=[o for o in s.objects if o.name.startswith('Truck cab') and not o.hide_render]
for c in cabs:
 cc=centre(c)
 for o in [o for o in s.objects if o.name.startswith('Windscreen') and not o.hide_render and (centre(o).xy-cc.xy).length<2 and not o.users_collection[0].name.startswith('LIBRARY')]:hide(o)
 hide(c)
print('REAL truck cab blocks removed',len(cabs),flush=True)

# 2. Forklift loads: stretch-wrapped cartons.
carton=next(m for m in bpy.data.materials if m.name.startswith('V9 stretch-wrapped cartons'))
loads=[o for o in s.objects if o.name.startswith('Contained load') and not o.hide_render]
for o in loads:
 for sl in o.material_slots:sl.link='OBJECT';sl.material=carton
 mark(*bbox(o))
print('REAL forklift loads wrapped',len(loads),flush=True)

# 3. Lone yellow stripes on the lab floors.
LABS=(((68,152),(-116,-74)),((90.5,129.5),(-46,-4)))
lanes=[o for o in s.objects if o.name.startswith('Floor safety lane') and not o.hide_render and any(x0<centre(o).x<x1 and y0<centre(o).y<y1 for (x0,x1),(y0,y1) in LABS)]
for o in lanes:hide(o)
print('REAL lab floor stripes removed',len(lanes),flush=True)

# 4. Microscopes.
n=0
for base in [o for o in s.objects if o.name.startswith('V4 | microscope base') and not o.hide_render]:
 blo,bhi=bbox(base);bc=(blo+bhi)/2
 parts=[base]+[o for o in s.objects if o.name.startswith('V4 | microscope') and o is not base and not o.hide_render and (centre(o).xy-bc.xy).length<.4]
 barrel=[o for o in parts if 'barrel' in o.name];stand=[o for o in parts if 'stand' in o.name]
 d=(centre(barrel[0]).xy-centre(stand[0]).xy) if barrel and stand else Vector((0,-1))
 fwd=Vector((d.x,0,0)) if abs(d.x)>abs(d.y) else Vector((0,d.y,0))
 for o in parts:hide(o)
 F=frame(Vector((bc.x,bc.y,blo.z)),fwd)
 box('V9 | Microscope base',F@T((0,0,.0225)),(.2,.26,.045),enamel)
 box('V9 | Microscope arm',F@T((0,-.095,.195)),(.055,.07,.30),enamel)
 box('V9 | Microscope arm head',F@T((0,-.035,.33)),(.055,.17,.06),enamel)
 box('V9 | Microscope stage',F@T((0,.03,.135)),(.15,.13,.012),black)
 box('V9 | Microscope stage carrier',F@T((0,-.055,.135)),(.05,.05,.03),enamel)
 cyl('V9 | Microscope illuminator',F@T((0,.03,.05)),.025,.01,chrome)
 for side in (-1,1):
  cyl('V9 | Microscope coarse focus',F@T((side*.042,-.095,.1))@rot_y(math.pi/2),.028,.02,black)
  cyl('V9 | Microscope fine focus',F@T((side*.06,-.095,.1))@rot_y(math.pi/2),.017,.018,black)
 cyl('V9 | Microscope nosepiece',F@T((0,.035,.285)),.035,.025,chrome)
 for k,(ox,oy) in enumerate(((-.018,.0),(.018,.0),(0,.02))):
  cyl('V9 | Microscope objective',F@T((ox,.035+oy,.255)),.007+.002*k,.035,chrome,12)
 box('V9 | Microscope head',F@T((0,.035,.33)),(.08,.11,.06),enamel)
 for side in (-1,1):
  tube=F@T((side*.018,.085,.375))@rot_x(math.radians(-55))
  cyl('V9 | Microscope eyepiece tube',tube,.012,.08,enamel,16)
  cyl('V9 | Microscope eyecup',tube@T((0,0,.045)),.014,.018,black,16)
 mark(Vector((bc.x-.3,bc.y-.3,blo.z)),Vector((bc.x+.3,bc.y+.3,blo.z+.45)));n+=1
print('REAL microscopes rebuilt',n,flush=True)

# 5. Fume hoods (1.8 x 0.9 m, worktop at 0.89 m, sash raised to 1.25 m, duct to the ceiling).
n=0
for fe in [o for o in s.objects if o.name.startswith('Fume enclosure') and not o.hide_render]:
 lo,hi=bbox(fe);c=(lo+hi)/2
 sash=[o for o in s.objects if o.name.startswith('Fume sash') and not o.hide_render and (centre(o).xy-c.xy).length<2]
 fwd=(centre(sash[0])-c) if sash else Vector((0,-1,0));fwd=Vector((fwd.x,0,0)) if abs(fwd.x)>abs(fwd.y) else Vector((0,fwd.y,0))
 fz=floor_at(c.x+2.5,c.y,lo.z+1) or lo.z
 ok,cl,nn,ii,oo,mm=s.ray_cast(VL.depsgraph,Vector((c.x,c.y,fz+2.6)),Vector((0,0,1)),distance=10);ceil=cl.z if ok else fz+4.5
 for o in [fe]+sash:hide(o)
 W,D=1.8,.9;F=frame(Vector((c.x,c.y,fz)),fwd)
 box('V9 | Fume hood base cabinet',F@T((0,-.025,.43)),(W,D-.05,.86),enamel)
 box('V9 | Fume hood cabinet seam',F@T((0,D/2-.045,.43)),(.01,.006,.8),seam)
 for side in (-1,1):box('V9 | Fume hood cabinet handle',F@T((side*.08,D/2-.03,.72)),(.025,.03,.22),steel)
 box('V9 | Fume hood worktop',F@T((0,0,.875)),(W-.16,D-.08,.03),epoxy)
 for side in (-1,1):box('V9 | Fume hood side panel',F@T((side*(W/2-.04),0,1.655)),(.08,D,1.55),enamel)
 box('V9 | Fume hood baffle',F@T((0,-(D/2-.04),1.545)),(W-.16,.04,1.31),baffle)
 box('V9 | Fume hood plenum',F@T((0,0,2.32)),(W,D,.26),enamel)
 box('V9 | Fume hood chamber lamp',F@T((0,.15,2.18)),(W-.3,.06,.02),lamp)
 box('V9 | Fume hood airfoil sill',F@T((0,D/2-.05,.9)),(W-.16,.08,.02),steel)
 box('V9 | Fume hood sash',F@T((0,D/2-.03,1.625)),(W-.18,.012,.75),glass)
 box('V9 | Fume hood sash handle',F@T((0,D/2-.01,1.25)),(W-.18,.04,.04),steel)
 for side in (-1,1):box('V9 | Fume hood sash track',F@T((side*(W/2-.09),D/2-.03,1.655)),(.02,.03,1.55),steel)
 box('V9 | Fume hood airflow monitor',F@T((W/2-.2,D/2+.001,2.32)),(.12,.004,.07),black)
 cyl('V9 | Fume hood exhaust duct',F@T((0,-.1,(2.45+ceil-fz)/2)),.15,ceil-fz-2.45,steel)
 mark(Vector((c.x-1.6,c.y-1.6,fz)),Vector((c.x+1.6,c.y+1.6,ceil)));n+=1
print('REAL fume hoods built',n,'ceiling',round(ceil-fz,2),flush=True)

# 6. (The oversized keyboard and cup on the second floor belong to the conference furniture kit, which fire_points.py
# returns to real size as a whole.)

# 7. Floor and road markings sit on the surface beneath them. Many stood 1-5 cm above it (37 cm at the gate
# crossing), so at eye level they read as strips lying on the floor; one hanging off the edge of its surface is removed.
MARK=('Floor safety lane','Warehouse aisle stripe','V8 | Parking bay','V8 | Broken centre marking','V8 | Dock keep-clear stripe',
 'V8 | Dock approach guide','Loading bay hazard stripe','Entrance crossing','V9 | Chemical walkway edge line')
SURF=re.compile(r'(?i)floor|road|court|apron|paving|link|forecourt|ground|site|slab|bund|hardstand|asphalt|landscape|foundation|junction')
def surface(x,y,z):
 dg=VL.depsgraph;o=Vector((x,y,z))
 for _ in range(10):
  ok,loc,n,i,obj,m=s.ray_cast(dg,o,Vector((0,0,-1)),distance=6)
  if not ok:return None
  oo=obj.original
  if not oo.hide_render and not oo.name.startswith(MARK) and n.z>.9 and SURF.search(oo.name):return loc.z
  o=loc-Vector((0,0,.0005))
VL.depsgraph.update();moved=gone=trimmed=0
for o in [o for o in s.objects if o.name.startswith(MARK) and not o.hide_render and o.type=='MESH']:
 lo,hi=bbox(o);c=(lo+hi)/2;W=o.matrix_world
 # Sample the marking itself (its corners pulled 5% towards the middle), not its bounding box.
 pts=[c]+[c.lerp(W@v.co,.95) for v in o.data.vertices]
 zc=surface(c.x,c.y,hi.z+.3)
 if zc is None:hide(o);gone+=1;continue
 off=[p for p in pts if (lambda z:z is None or abs(z-zc)>.05)(surface(p.x,p.y,hi.z+.3))]
 if off:
  long_x=(hi.x-lo.x)>=(hi.y-lo.y);length=(hi.x-lo.x) if long_x else (hi.y-lo.y)
  if length<8:hide(o);gone+=1;continue
  # A long line running off its floor (through a wall) is cut back to the stretch over that floor.
  a0,a1=(lo.x,hi.x) if long_x else (lo.y,hi.y);steps=[a0+(a1-a0)*i/200 for i in range(201)]
  good=[t for t in steps if (lambda z:z is not None and abs(z-zc)<.05)(surface(t if long_x else c.x,c.y if long_x else t,hi.z+.3))]
  b0,b1=min(good)+.05,max(good)-.05;P=Vector((b0,c.y,c.z)) if long_x else Vector((c.x,b0,c.z))
  k=(b1-b0)/(a1-a0);S=Matrix.Diagonal(((k,1,1) if long_x else (1,k,1))+(1,))
  mark(lo,hi);o.matrix_world=T(P)@S@T(-Vector((a0,c.y,c.z) if long_x else (c.x,a0,c.z)))@o.matrix_world;trimmed+=1
  lo,hi=bbox(o)
 dz=zc+.002-lo.z
 if abs(dz)>.003:mark(lo,hi);o.matrix_world=T((0,0,dz))@o.matrix_world;moved+=1
print('REAL floor markings settled',moved,'trimmed to their floor',trimmed,'removed (off their surface)',gone,flush=True)

s['v9_scale_regions']=json.dumps(regions);s['v9_realism_fixed']=True
print('REAL done',flush=True)
