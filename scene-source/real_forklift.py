"""Real forklift model (client request, 2 November 2026), applied after road_fixes.py.

The client rejected the hand-built forklifts (a box on four wheels with two posts) and supplied a modelled
counterbalance forklift (factory/assets/forklift/Forklift.fbx, from the client's download 48-forklift.rar). It is
imported once into the library collection 'V9 | Forklift model', scaled to a 2.5-tonne class truck (overhead guard
2.3 m, mast 2.2 m, 1.1 m wide, 0.65 m drive tyres), its fork blades lengthened to a standard 1.07 m, and given
materials: yellow body, black guard, mast and carriage, forged steel forks, rubber tyres, vinyl seat, lit head lamps
and an amber beacon. The three old forklifts are hidden and replaced by instances of it:

- Warehouse A carries a black mass bag on a pallet, forks first, and drives 4.1 m along the aisle during the
  final camera pan (it follows the old forklift's animated counterweight, which stays hidden).
- Warehouse B stands parked in the background.
- The mechanical hall's forklift stands where the old one stood.

Changed regions go to the scene's 'v9_forklift_regions' for changed_frames.py --key v9_forklift_regions.
"""
import bpy,bmesh,math,json,re
from pathlib import Path
from mathutils import Vector,Matrix

s=bpy.context.scene
if s.get('v9_forklift_fixed'):raise RuntimeError('real_forklift.py has already been applied to this file')
MODEL=Path(__file__).resolve().parents[2]/'factory'/'assets'/'forklift'/'Forklift.fbx'
SCALE=.45
regions=[]
def bbox_pts(pts):return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def bbox(o):return bbox_pts([o.matrix_world@Vector(c) for c in o.bound_box])
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
s.frame_set(1)
for l in s.view_layers:l.use='Complete' in l.name

# 1. Import the model and bake every part's transform into its mesh.
before=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=str(MODEL))
new=[o for o in bpy.data.objects if o not in before]
meshes=[o for o in new if o.type=='MESH']
for o in meshes:
 M=o.matrix_world.copy()
 if o.data.users>1:o.data=o.data.copy()
 o.data.transform(M);o.parent=None;o.matrix_world=Matrix()
for o in new:
 if o.type!='MESH':bpy.data.objects.remove(o)
base=lambda o:re.sub(r'\.\d{3}$','',o.name)
part={base(o):o for o in meshes}

# 2. Model space: wheelbase centre on the ground at the origin, forks pointing -y, real size.
def lo_hi(o):return bbox_pts([v.co for v in o.data.vertices])
fx=(sum(lo_hi(part['Tube'])[i].x for i in (0,1))/2+sum(lo_hi(part['Tube_2'])[i].x for i in (0,1))/2)/2
gz=min(lo_hi(part[k])[0].z for k in ('Tube','Tube_2'))
G=Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Scale(SCALE,4)@Matrix.Translation((-fx,0,-gz))
for o in meshes:o.data.transform(G)
# Fork blades to a standard 1.07 m: stretch everything ahead of the shanks.
fork=part['Cube_13_2'];flo,fhi=lo_hi(fork);shank=fhi.y-.06;k=1.07/(shank-flo.y)
for v in fork.data.vertices:
 if v.co.y<shank-.005:v.co.y=shank+(v.co.y-shank)*k
fork.data.update()

# 3. Materials.
def mat(name,rgb,rough,metal=0.,emit=None,strength=0.):
 m=bpy.data.materials.new('V9 | Forklift '+name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
 b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=strength
 m.diffuse_color=(*rgb,1);return m
PAINT=mat('yellow paint',(.80,.50,.03),.38)
BLACK=mat('black powder coat',(.018,.019,.021),.55)
CHASSIS=mat('chassis',(.035,.036,.04),.5,.2)
STEEL=mat('fork steel',(.05,.05,.05),.45,.8)
RUBBER=mat('tyre rubber',(.014,.014,.014),.88)
RIM=mat('wheel rim',(.52,.52,.5),.4,.6)
VINYL=mat('seat vinyl',(.02,.02,.022),.45)
LENS=mat('lamp lens',(.9,.9,.86),.08,emit=(1,.95,.85),strength=1.5)
AMBER=mat('amber beacon',(1,.42,.03),.2,emit=(1,.42,.03),strength=3)
ROLE={'Cube_3':PAINT,'Cube_3_2':CHASSIS,'Cube_13_2':STEEL,'Tube':RUBBER,'Tube_2':RUBBER,'Cylinder_2':RIM,'Cylinder_3':RIM,
 'back_shaft_':STEEL,'front_shaft':STEEL,'Cube_4':VINYL,'Cube_6':VINYL,'Cube_13':VINYL,'Panel':CHASSIS,'Cylinder_4_2':CHASSIS}
NAME={'Roof':'overhead guard','Cube_12_2_2':'mast','Cube_13_2':'fork','Tube':'tyre front','Tube_2':'tyre rear','Cube_3_2':'body',
 'Cube_3':'hood','Sphere':'head lamps','Tube_3':'steering wheel','Cube_4':'seat','Cube_6':'seat back','Sweep':'carriage'}
for b_,o in part.items():
 slots=[re.sub(r'\.\d{3}$','',m.name) if m else '' for m in o.data.materials]
 o.data.materials.clear()
 for sl in slots or ['']:
  o.data.materials.append(PAINT if sl=='Mat' else LENS if sl=='Mat.2' else ROLE.get(b_,BLACK))
 o.name='V9 | Forklift '+NAME.get(b_,'part '+b_)
# An amber beacon on the rear of the overhead guard.
g_lo,g_hi=lo_hi(part['Roof'])
bm=bmesh.new()
bmesh.ops.create_cone(bm,cap_ends=True,segments=20,radius1=.05,radius2=.05,depth=.04,matrix=Matrix.Translation((g_hi.x-.15,g_hi.y-.12,g_hi.z+.02)))
bmesh.ops.create_cone(bm,cap_ends=True,segments=20,radius1=.045,radius2=.035,depth=.08,matrix=Matrix.Translation((g_hi.x-.15,g_hi.y-.12,g_hi.z+.08)))
me=bpy.data.meshes.new('V9 | Forklift beacon');bm.to_mesh(me);bm.free();me.materials.append(BLACK);me.materials.append(AMBER)
for p in me.polygons:p.material_index=1 if p.center.z>g_hi.z+.045 else 0
bea=bpy.data.objects.new('V9 | Forklift beacon',me);meshes.append(bea)

# 4. The library collection (not linked to the scene, like the bulk bag kit) holds the model.
lib=bpy.data.collections.new('V9 | Forklift model')
for o in meshes:
 for c in list(o.users_collection):c.objects.unlink(o)
 lib.objects.link(o)
mlo,mhi=bbox_pts([v.co for o in meshes for v in o.data.vertices])
print('FORKLIFT model size',tuple(round(x,2) for x in mhi-mlo),flush=True)
flo,fhi=lo_hi(fork)
fork_top=max(v.co.z for v in fork.data.vertices if v.co.y<shank-.2)
print('FORKLIFT fork blade',round(shank-flo.y,2),'m, top',round(fork_top,3),flush=True)

# 5. Hide the old forklifts and stand the new ones in their places.
s.frame_set(1)
olds=[o for o in s.objects if o.name.startswith('Forklift ')]
# The old trucks' overhead guards (posts and roof) are separate objects standing on each counterweight.
cws=[bbox(o) for o in olds if o.name.startswith('Forklift counterweight') and not o.hide_render]
for o in s.objects:
 if o.name.startswith(('Overhead guard post','Overhead safety guard')):
  lo,hi=bbox(o);c=(lo+hi)/2
  if any(abs(c.x-(a.x+b.x)/2)<2 and abs(c.y-(a.y+b.y)/2)<2 for a,b in cws):olds.append(o)
for o in olds:
 if not o.hide_render:mark(*bbox(o))
was={o.name:o.hide_viewport for o in s.objects}
for o in olds:o.hide_render=True
for o in s.objects:
 if o.hide_render:o.hide_viewport=True
VL=next(l for l in s.view_layers if l.use);dg=VL.depsgraph;dg.update()
def floor_at(x,y,z):
 ok,loc,n,i,ob,m=s.ray_cast(dg,Vector((x,y,z)),Vector((0,0,-1)),distance=6);return loc.z if ok else None
fleet=bpy.data.collections.new('V9 | Forklifts');s.collection.children.link(fleet)
def place(name,x,y,zref,yaw):
 z=floor_at(x,y,zref);W=Matrix.Translation((x,y,z))@Matrix.Rotation(yaw,4,'Z')
 e=bpy.data.objects.new(name,None);e.instance_type='COLLECTION';e.instance_collection=lib;fleet.objects.link(e);e.matrix_world=W
 mark(*bbox_pts([W@Vector((a,b_,c)) for a in(mlo.x,mhi.x) for b_ in(mlo.y,mhi.y) for c in(mlo.z,mhi.z)]));return e,W
# Warehouse A drives +x: forks first, wheelbase centre a little ahead of the old counterweight.
cw=s.objects['Forklift counterweight'];p1=cw.matrix_world.translation.copy()
s.frame_set(191);p2=cw.matrix_world.translation.copy();s.frame_set(1)
d=(p2-p1);d.z=0;d.normalize();yaw=math.atan2(d.x,-d.y)
A,WA=place('V9 | Forklift A (carrying)',p1.x+d.x*.3,p1.y+d.y*.3,p1.z,yaw)
A.parent=cw;A.matrix_parent_inverse=cw.matrix_world.inverted();A.matrix_basis=WA
bag=s.objects['V9 | Nov2 forklift black mass bag']
bag.parent=cw;bag.matrix_parent_inverse=cw.matrix_world.inverted()
bag.matrix_basis=WA@Matrix.Translation((0,shank-.02-.5,fork_top-.1))   # pallet against the fork shanks, deck on the blades
mark(*bbox_pts([WA@Vector(v) for v in ((mlo.x,mlo.y-2,mlo.z),(mhi.x,mhi.y,mhi.z))]))
s.frame_set(191);dg.update();mark(*bbox_pts([A.matrix_world@Vector((a,b_,c)) for a in(mlo.x,mhi.x) for b_ in(mlo.y,mhi.y) for c in(mlo.z,mhi.z)]));s.frame_set(1)
# Warehouse B, parked facing -x where the old one stood; the mechanical hall's facing -y.
def wheel_centre(names):
 c=[(bbox(s.objects[n])[0]+bbox(s.objects[n])[1])/2 for n in names];return sum(c,Vector())/len(c)
cB=wheel_centre(['Forklift tyre.004','Forklift tyre.005','Forklift tyre.006','Forklift tyre.007'])
place('V9 | Forklift B (parked)',cB.x,cB.y,cB.z,-math.pi/2)
cM=wheel_centre(['Forklift tyre.008','Forklift tyre.009','Forklift tyre.010','Forklift tyre.011'])
place('V9 | Forklift mechanical hall',cM.x,cM.y,cM.z,0.)
for o in s.objects:o.hide_viewport=was.get(o.name,o.hide_viewport)
print('FORKLIFT placed A at',tuple(round(x,2) for x in WA.translation),'B at',tuple(round(x,2) for x in cB),'mechanical at',tuple(round(x,2) for x in cM),flush=True)

s['v9_forklift_regions']=json.dumps(regions);s['v9_forklift_fixed']=True
