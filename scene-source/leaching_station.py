"""Leaching station in the chemical hall (client request, 2 November 2026), applied after client_changes_nov2.py.

The client liked the pilot-size filter press and asked for many of them, set out in a grid at the front of the hall
as a "leaching station". FP-301 is joined by eleven more pilot presses (FP-303 to FP-313) in a grid of three
columns and four rows directly ahead of the visitor's final view, in front of the vessels; each has its guard rail,
control panel and number plate. A marked bay with lines between the rows and a LEACHING STATION sign facing the way
the visitor comes in complete it. The new presses stand still (FP-301 and FP-302 keep their animation).

Changed regions go to the scene's 'v9_leach_regions' for changed_frames.py --key v9_leach_regions.
"""
import bpy,bmesh,math,json
from mathutils import Vector,Matrix

s=bpy.context.scene
if s.get('v9_leach_fixed'):raise RuntimeError('leaching_station.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
s.frame_set(1)
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
col=bpy.data.collections.new('V9 | Leaching station');s.collection.children.link(col)

# The pilot press as it stands now (FP-301), with its screen.
src=[o for o in s.objects if not o.hide_render and o.type in('MESH','CURVE','FONT') and (o.name.startswith(('FP-301','V9 | FP-301')) or (o.name.startswith(('LCD bezel','LCD luminous','V6 | readable process')) and 57<(bbox(o)[0].x+bbox(o)[1].x)/2<64.5 and 100.5<(bbox(o)[0].y+bbox(o)[1].y)/2<105.5))]
lo=Vector([min(bbox(o)[0][i] for o in src) for i in range(3)]);hi=Vector([max(bbox(o)[1][i] for o in src) for i in range(3)])
x0,y0=(lo.x+hi.x)/2,(lo.y+hi.y)/2
DX,DY=7.5,6.0;cols_=[x0-DX,x0,x0+DX];rows_=[y0+k*DY for k in range(4)]
n=3
for r,y in enumerate(rows_):
 for c,x in enumerate(cols_):
  if r==0 and c==1:continue   # FP-301 already stands there
  tag=f'FP-3{n:02d}';n+=1;d=Matrix.Translation((x-x0,y-y0,0))
  for o in src:
   k=o.copy()
   if o.type=='FONT':k.data=o.data.copy();k.data.body=k.data.body.replace('FP-301',tag)
   k.animation_data_clear();col.objects.link(k);k.name=o.name.replace('FP-301',tag);k.matrix_world=d@o.matrix_world
  mark(lo+d.translation,hi+d.translation)
print('LEACH pilot presses added',n-3,flush=True)

# Marked bay round the station and its sign.
PAINT=bpy.data.materials.get('V9 walkway line paint') or bpy.data.materials.get('yellow')
fz=.962
bx0,bx1=lo.x-DX-1.0,hi.x+DX+1.0;by0,by1=lo.y-1.0,hi.y+3*DY+1.0
def box(name,a,b,m):
 me=bpy.data.meshes.new(name);bm=bmesh.new();vs=bmesh.ops.create_cube(bm,size=1)['verts'];a,b=Vector(a),Vector(b)
 bmesh.ops.transform(bm,matrix=Matrix.Translation((a+b)/2)@Matrix.Diagonal((*(b-a),1)),verts=vs);bm.to_mesh(me);bm.free();me.materials.append(m)
 o=bpy.data.objects.new(name,me);col.objects.link(o);mark(*bbox(o));return o
for a,b in(((bx0,by0),(bx1,by0+.1)),((bx0,by1-.1),(bx1,by1)),((bx0,by0),(bx0+.1,by1)),((bx1-.1,by0),(bx1,by1)))+tuple(((bx0,y0+(k+.5)*DY-.05),(bx1,y0+(k+.5)*DY+.05)) for k in range(3)):
 box('V9 | Leaching station bay line',(a[0],a[1],fz),(b[0],b[1],fz+.003),PAINT)
def mat(name,rgb,rough=.5,metal=0.):
 m=bpy.data.materials.new('V9 | Leach '+name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;m.diffuse_color=(*rgb,1);return m
BOARD,BLUE,POST=mat('sign board',(.85,.86,.86),.45),mat('sign lettering',(.0,.18,.4),.4),mat('sign post',(.55,.56,.58),.35,.8)
cam=Vector((46.0,90.0));sx,sy=bx0+1.6,by0-.9;to=(cam-Vector((sx,sy))).normalized();rot=math.atan2(to.x,-to.y)
R=Matrix.Translation((sx,sy,fz))@Matrix.Rotation(rot,4,'Z')
parts=[]
me=bpy.data.meshes.new('V9 | Leaching station sign');bm=bmesh.new()
def add(a,b):
 vs=bmesh.ops.create_cube(bm,size=1)['verts'];a,b=Vector(a),Vector(b);bmesh.ops.transform(bm,matrix=Matrix.Translation((a+b)/2)@Matrix.Diagonal((*(b-a),1)),verts=vs);return vs
for x in(-1.25,1.25):add((x-.04,-.04,0),(x+.04,.04,2.3))
add((-1.4,-.03,1.55),(1.4,.03,2.25))
bm.to_mesh(me);bm.free();me.materials.append(POST);me.materials.append(BOARD)
for p in me.polygons:p.material_index=1 if p.center.z>1.5 and abs(p.center.x)<1.38 else 0
sign=bpy.data.objects.new('V9 | Leaching station sign',me);col.objects.link(sign);sign.matrix_world=R;mark(*bbox(sign))
for i,(txt,size,z) in enumerate((('LEACHING STATION',.25,1.93),('PILOT FILTER PRESSES',.12,1.66))):
 cu=bpy.data.curves.new(f'V9 | Leaching station sign text {i}','FONT');cu.body=txt;cu.size=size;cu.align_x='CENTER';cu.extrude=.003;cu.materials.append(BLUE)
 t=bpy.data.objects.new(cu.name,cu);col.objects.link(t);t.matrix_world=R@Matrix.Translation((0,-.035,z))@Matrix.Rotation(math.pi/2,4,'X');mark(*bbox(t))
print('LEACH bay and sign placed',flush=True)

s['v9_leach_regions']=json.dumps(regions);s['v9_leach_fixed']=True
