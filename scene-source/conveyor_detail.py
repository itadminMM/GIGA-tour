"""Mechanical hall conveyor casings (strict review, 29 October), applied after fire_points.py.

At eye level the enclosed transfer conveyors read as long blank grey boxes: their rollers and cover are above the
eye. Each casing side gets vertical stiffener ribs every 1.5 m and a bolted access hatch with handles every 4.5 m,
as on real enclosed belt-conveyor casings.

Changed regions go to the scene's 'v9_conveyor_regions' for changed_frames.py --key v9_conveyor_regions.
"""
import bpy,bmesh,json
from mathutils import Vector

s=bpy.context.scene
# Runs once: a second run would add a second set of ribs and hatches.
if bpy.data.collections.get('V9 | Conveyor casing detail'):raise RuntimeError('conveyor_detail.py has already been applied to this file')
col=bpy.data.collections.new('V9 | Conveyor casing detail');s.collection.children.link(col)
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mat(name,rgb,metal=0,rough=.5):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF']
 p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
steel=mat('V9 galvanised steel',(.5,.52,.53),.8,.42);hatch=mat('V9 conveyor hatch',(.42,.45,.47),.6,.45);seam=mat('V9 cabinet door seam',(.04,.045,.05),0,.6)
mesh=bpy.data.meshes.new('V9 | conveyor detail box');bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.to_mesh(mesh);bm.free()
def box(name,c,d,m):
 o=bpy.data.objects.new(name,mesh);col.objects.link(o);o.location=c;o.scale=d
 o.material_slots[0].link='OBJECT';o.material_slots[0].material=m
 c,d=Vector(c),Vector(d);regions.append([round(v,3) for v in (*(c-d/2),*(c+d/2))])
mesh.materials.append(steel)
n=0
for cv in [o for o in s.objects if o.name.startswith('Enclosed transfer conveyor') and not o.hide_render]:
 lo,hi=bbox(cv);along_y=(hi.y-lo.y)>(hi.x-lo.x);a0,a1=(lo.y,hi.y) if along_y else (lo.x,hi.x);zc=(lo.z+hi.z)/2;h=hi.z-lo.z
 for side,face in ((-1,lo.x if along_y else lo.y),(1,hi.x if along_y else hi.y)):
  def at(t,off):return (face+side*off,t,0) if along_y else (t,face+side*off,0)
  t=a0+.75
  while t<a1-.5:
   p=at(t,.015);box('V9 | Conveyor casing rib',(p[0],p[1],zc),(.03,.06,h) if along_y else (.06,.03,h),steel);t+=1.5
  t=a0+2.25
  while t<a1-1.5:
   p=at(t,.012);box('V9 | Conveyor access hatch',(p[0],p[1],zc),(.02,1.0,.75) if along_y else (1.0,.02,.75),hatch)
   p=at(t,.008);box('V9 | Conveyor hatch seam',(p[0],p[1],zc),(.014,1.04,.79) if along_y else (1.04,.014,.79),seam)
   for k in (-.3,.3):
    p=at(t+k,.035);box('V9 | Conveyor hatch handle',(p[0],p[1],zc+.2),(.03,.025,.14) if along_y else (.025,.03,.14),steel)
   t+=4.5
 n+=1
print('CONVEYOR casings detailed',n,flush=True)
s['v9_conveyor_regions']=json.dumps(regions)
