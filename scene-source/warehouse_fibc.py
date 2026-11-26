"""Black mass storage (client request, 28 October), applied after realism_fixes.py.

The warehouse holds black mass in one-tonne FIBC bulk bags: white woven polypropylene with yellow seam lines,
0.92 x 0.92 m and about 1 m tall, with four lifting loops at the corners and the black mass showing at the open top,
each on a timber pallet. A marked block-stack bay in front of the first rack row holds twelve bags, and the bottom
level of the two rack runs nearest the entrance holds bags instead of cartons.

The changed regions are stored in the scene as 'v9_fibc_regions' for changed_frames.py --key v9_fibc_regions.
"""
import bpy,bmesh,math,random,json,re
from mathutils import Vector,Matrix

s=bpy.context.scene
# Runs once: a second run would stack a second set of bags on the first.
if bpy.data.collections.get('V9 | FIBC black mass bag'):raise RuntimeError('warehouse_fibc.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
VL=next(l for l in s.view_layers if l.use)
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def centre(o):lo,hi=bbox(o);return (lo+hi)/2
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])

# Materials.
def principled(name):
 m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;return m,t,t.nodes['Principled BSDF']
pp,t,p=principled('V9 FIBC woven polypropylene')
p.inputs['Roughness'].default_value=.62
tc=t.nodes.new('ShaderNodeTexCoord');sx=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(tc.outputs['Object'],sx.inputs[0])
geo=t.nodes.new('ShaderNodeNewGeometry');sn=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(geo.outputs['Normal'],sn.inputs[0])
def m(op,a,b=None):
 n=t.nodes.new('ShaderNodeMath');n.operation=op
 for i,v in enumerate((a,b)):
  if v is None:continue
  if isinstance(v,(int,float)):n.inputs[i].default_value=v
  else:t.links.new(v,n.inputs[i])
 return n.outputs[0]
# The horizontal coordinate along each side: y on the two sides facing x, x on the two facing y. Choosing the side by
# position, not by the bulging surface's normal, keeps the seam lines straight.
fx=m('GREATER_THAN',m('ABSOLUTE',sx.outputs['X']),m('ABSOLUTE',sx.outputs['Y']))
u=m('ADD',m('MULTIPLY',sx.outputs['Y'],fx),m('MULTIPLY',sx.outputs['X'],m('SUBTRACT',1,fx)))
au=m('ABSOLUTE',u);side=m('LESS_THAN',m('ABSOLUTE',sn.outputs['Z']),.5)
line=m('MAXIMUM',m('LESS_THAN',m('ABSOLUTE',m('SUBTRACT',au,.2)),.005),m('LESS_THAN',m('ABSOLUTE',m('SUBTRACT',au,.34)),.005))
mix=t.nodes.new('ShaderNodeMix');mix.data_type='RGBA';mix.inputs['A'].default_value=(.8,.81,.78,1);mix.inputs['B'].default_value=(.78,.68,.3,1)
t.links.new(m('MULTIPLY',line,side),mix.inputs['Factor']);t.links.new(mix.outputs['Result'],p.inputs['Base Color'])
weave=t.nodes.new('ShaderNodeTexNoise');weave.inputs['Scale'].default_value=260;weave.inputs['Detail'].default_value=1
bump=t.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;t.links.new(weave.outputs['Fac'],bump.inputs['Height']);t.links.new(bump.outputs['Normal'],p.inputs['Normal'])
# Black mass is a matt powder: almost no specular, so it stays black at the grazing eye-level angle.
mass,t2,p2=principled('V9 black mass');p2.inputs['Base Color'].default_value=(.012,.012,.014,1);p2.inputs['Roughness'].default_value=1
p2.inputs['Specular IOR Level'].default_value=.08
gr=t2.nodes.new('ShaderNodeTexNoise');gr.inputs['Scale'].default_value=70;b2=t2.nodes.new('ShaderNodeBump');b2.inputs['Strength'].default_value=.45
t2.links.new(gr.outputs['Fac'],b2.inputs['Height']);t2.links.new(b2.outputs['Normal'],p2.inputs['Normal'])
wood=bpy.data.materials.get('wood') or principled('V9 pallet timber')[0]
paint=bpy.data.materials.get('V9 walkway line paint') or bpy.data.materials.get('yellow')

# The bag, built once and placed as collection instances.
bag=bpy.data.collections.new('V9 | FIBC black mass bag')
def obj(name,bm,material,coll=bag):
 me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(material);o=bpy.data.objects.new(name,me);coll.objects.link(o);return o
P=.122   # pallet height
bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=8,use_grid_fill=True)
for v in bm.verts:
 u,w,h=v.co.x*2,v.co.y*2,v.co.z+.5
 b=.075*(1-(2*h-1)**2)
 v.co.x=.46*u*(1+b*(1-w*w));v.co.y=.46*w*(1+b*(1-u*u));v.co.z=P+h*1.0
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.z>.9 and f.calc_center_median().z>P+.99],context='FACES')
body=obj('V9 | FIBC bag body',bm,pp)
body.modifiers.new('wall','SOLIDIFY').thickness=.004;sub=body.modifiers.new('soft','SUBSURF');sub.levels=1;sub.render_levels=2
bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=12,radius=1)
# The filled bag's black mass heaps a few centimetres above the rim, so it shows from eye height.
for v in bm.verts:
 # Pushed out towards a rounded square so the powder fills the corners of the bag, not a disc in the middle.
 th=math.atan2(v.co.y,v.co.x);sq=1+.7*(1/max(abs(math.cos(th)),abs(math.sin(th)))-1)
 v.co.x*=.45*sq;v.co.y*=.45*sq;v.co.z=P+.97+max(v.co.z,0)*.07+(math.sin(v.co.x*31)*math.cos(v.co.y*23))*.006
obj('V9 | FIBC black mass',bm,mass)
webbing=principled('V9 FIBC webbing')[0];webbing.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.78,.78,.76,1)
# Lifting loop: a 35 mm webbing strap wrapped round the corner, one leg sewn flat on each side for 25 cm below the rim,
# arching about 25 cm above it.
for sx,sy in ((1,1),(-1,1),(-1,-1),(1,-1)):
 cxy=Vector((sx*.445,sy*.445,0));nA=Vector((0,sy,0));nB=Vector((sx,0,0))
 A=cxy+Vector((-sx*.08,sy*.007,0));B=cxy+Vector((sx*.007,-sy*.08,0))
 pts=[(Vector((A.x,A.y,z)),nA) for z in (-.25,0,.15)]
 for i in range(1,12):
  t=i/12;p=A.lerp(B,t)+Vector((sx,sy,0)).normalized()*.03*math.sin(math.pi*t);p.z=.15+.11*math.sin(math.pi*t)
  pts.append((p,nA.lerp(nB,t).normalized()))
 pts+=[(Vector((B.x,B.y,z)),nB) for z in (.15,0,-.25)]
 bm=bmesh.new();rows=[]
 for i,(p,n) in enumerate(pts):
  tg=(pts[min(i+1,len(pts)-1)][0]-pts[max(i-1,0)][0]).normalized();w=tg.cross(n).normalized()*.0175
  rows.append((bm.verts.new(p-w+Vector((0,0,P+1.0))),bm.verts.new(p+w+Vector((0,0,P+1.0)))))
 for (a0,b0),(a1,b1) in zip(rows,rows[1:]):bm.faces.new((a0,b0,b1,a1))
 loop=obj('V9 | FIBC lifting loop',bm,webbing);loop.modifiers.new('strap','SOLIDIFY').thickness=.004
for i,x in enumerate((-.55,0,.55)):
 bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.transform(bm,matrix=Matrix.Translation((x,0,.05))@Matrix.Diagonal((.1,1.0,.1,1)),verts=bm.verts[:]);obj('V9 | FIBC pallet stringer',bm,wood)
for j,y in enumerate((-.43,-.215,0,.215,.43)):
 bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.transform(bm,matrix=Matrix.Translation((0,y,.111))@Matrix.Diagonal((1.2,.14,.022,1)),verts=bm.verts[:]);obj('V9 | FIBC pallet deck board',bm,wood)

store=bpy.data.collections.new('V9 | Warehouse black mass');s.collection.children.link(store)
rng=random.Random(9)
def place(x,y,z,yaw=0):
 e=bpy.data.objects.new('V9 | FIBC black mass bag',None);store.objects.link(e);e.instance_type='COLLECTION';e.instance_collection=bag
 e.empty_display_size=.5;e.location=(x+rng.uniform(-.03,.03),y+rng.uniform(-.03,.03),z);e.rotation_euler.z=yaw+math.radians(rng.uniform(-4,4))
 e.scale=(1,1,rng.uniform(.95,1.05));mark(Vector((x-.75,y-.75,z)),Vector((x+.75,y+.75,z+1.35)));return e
def floor_at(x,y,z):
 dg=VL.depsgraph;dg.update();o=Vector((x,y,z))
 for _ in range(12):
  ok,loc,n,i,ob,mm=s.ray_cast(dg,o,Vector((0,0,-1)),distance=8)
  if not ok:return None
  if not ob.original.hide_render and re.search(r'(?i)floor|slab',ob.original.name):return loc.z
  o=loc-Vector((0,0,.001))

# 1. Block-stack bay in front of the first rack row, marked out on the floor.
x0,y0,nx_,ny_,px,py=-80.0,-124.0,4,3,1.35,1.2
fz=floor_at(x0+2,y0+1,3)
clash=[o.name for o in s.objects if not o.hide_render and o.type=='MESH' and not re.search(r'(?i)floor|stripe|lane|grime|foundation',o.name) and (lambda lo,hi:lo.x<x0+(nx_-1)*px+.8 and hi.x>x0-.8 and lo.y<y0+(ny_-1)*py+.8 and hi.y>y0-.8 and lo.z<fz+1.4 and hi.z>fz+.01)(*bbox(o))]
print('FIBC bay clashes',clash,flush=True)
for i in range(nx_):
 for j in range(ny_):place(x0+i*px,y0+j*py,fz)
bx0,bx1,by0,by1=x0-.95,x0+(nx_-1)*px+.95,y0-.85,y0+(ny_-1)*py+.85
for (a,b,c,d) in ((bx0,bx1,by0,by0),(bx0,bx1,by1,by1),(bx0,bx0,by0,by1),(bx1,bx1,by0,by1)):
 me=bpy.data.meshes.new('V9 | Black mass bay line');bmx=bmesh.new();bmesh.ops.create_cube(bmx,size=1);bmx.to_mesh(me);bmx.free();me.materials.append(paint)
 o=bpy.data.objects.new('V9 | Black mass bay line',me);store.objects.link(o)
 o.location=((a+b)/2,(c+d)/2,fz+.002);o.scale=(max(b-a,.08),max(d-c,.08),.004)
print('FIBC bay bags',nx_*ny_,'floor',round(fz,3),flush=True)

# 2. Bottom rack level of the two runs nearest the entrance: bags instead of carton loads.
n=0
for L in [o for o in s.objects if o.name.startswith('Contained material pallet') and not o.hide_render]:
 lo,hi=bbox(L);c=(lo+hi)/2
 if not(-117.5<c.y<-114.5 and (-83<c.x<-73 or -65<c.x<-55)) or lo.z>fz+.5:continue
 mark(lo,hi);L.hide_render=True;L.hide_viewport=True;place(c.x,c.y,lo.z);n+=1
print('FIBC rack positions',n,flush=True)

s['v9_fibc_regions']=json.dumps(regions)
