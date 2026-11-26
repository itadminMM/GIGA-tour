"""Realism pass for the refining-hall journey (applied on top of Giga_Mines_Realism_Review_v8.blend).

- Opens the refining-hall portal and removes envelope parts left 9 m in front of the hall by the v8 move.
- Replaces the black world with a physical sky, a surrounding landscape and an aerial haze.
- Gives the hall floor, stainless vessels and wall cladding measured-looking surface variation.
- Removes stylised staff from the hall so close-up frames do not read as toys.
Idempotent per session: run once after opening the v8 file.
"""
import bpy,math
from pathlib import Path
from mathutils import Vector,Matrix

s=bpy.context.scene
HERE=Path(__file__).resolve().parent if '__file__' in globals() else Path('.')
TEX=HERE.parent.parent/'factory'/'assets'/'polyhaven'
HALL=(32,128,87,203)  # x0,x1,y0,y1 of the refining hall

def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box]
 return [min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]
def hide(o):o.hide_render=True;o.hide_viewport=True

# 1. Leftover v5 envelope parts at the hall's pre-v8 position.
LEFT=('V5 | Factory concrete base','V5 | Factory eaves flashing','V5 | Box gutter','V5 | Factory rainwater downpipe','V5 | Downpipe wall clip','V5 | Side concrete base','V5 | Side roof perimeter flashing','V5 | Folded corner flashing','V5 | Cladding panel joint')
removed=0
for o in s.objects:
 if not o.name.startswith(LEFT) or o.hide_render:continue
 lo,hi=bbox(o);cx,cy=(lo[0]+hi[0])/2,(lo[1]+hi[1])/2
 if 28<cx<132 and lo[1]<86.2 and 60<cy<210:hide(o);removed+=1
print('PASS leftover envelope parts hidden',removed)

# 2. Open the portal: the profiled cladding sheet in front of it runs to the ground.
sheet=bpy.data.objects.get('V5 | Chemical Processing profiled metal wall.001')
if sheet and not sheet.hide_render:
 lo,hi=bbox(sheet);top=hi[2];bottom=7.25;k=(top-bottom)/(top-lo[2])
 upper=sheet.copy();s.collection.objects.link(upper);upper.name='V9 | Portal head cladding'
 upper.matrix_world=Matrix.Translation((0,0,top))@Matrix.Diagonal((1,1,k,1))@Matrix.Translation((0,0,-top))@sheet.matrix_world
 hide(sheet)

# 3. Staff inside the hall.
for o in s.objects:
 if any(c.name=='V6 | Scanned staff' for c in o.users_collection):
  lo,hi=bbox(o)
  if HALL[0]<(lo[0]+hi[0])/2<HALL[1] and HALL[2]<(lo[1]+hi[1])/2<HALL[3]:hide(o)

# 4. Physical sky with a separate, controllable key sun.
sun=bpy.data.objects.get('Afternoon sun')
to_sun=(sun.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
w=bpy.data.worlds.new('V9 physical sky');w.use_nodes=True;nt=w.node_tree;nt.nodes.clear()
sky=nt.nodes.new('ShaderNodeTexSky')
for t in ('MULTIPLE_SCATTERING','SINGLE_SCATTERING','NISHITA','HOSEK_WILKIE'):
 try:sky.sky_type=t;break
 except Exception:pass
for k,v in (('sun_disc',False),('sun_elevation',math.asin(to_sun.z)),('sun_rotation',math.atan2(to_sun.x,to_sun.y)),('altitude',200.0),('air_density',1.4),('dust_density',2.2),('aerosol_density',2.2),('ozone_density',1.0)):
 try:setattr(sky,k,v)
 except Exception:pass
bg=nt.nodes.new('ShaderNodeBackground');bg.inputs['Strength'].default_value=0.42
out=nt.nodes.new('ShaderNodeOutputWorld');nt.links.new(sky.outputs[0],bg.inputs[0]);nt.links.new(bg.outputs[0],out.inputs[0])
s.world=w;s.render.film_transparent=False
sun.data.energy=4.2;sun.data.color=(1.0,.94,.86);sun.data.angle=math.radians(.6)

# 5. Landscape beyond the compound so the site no longer floats in a void.
def node_mat(name):
 m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;return m,t,t.nodes['Principled BSDF']
ground,gt,gp=node_mat('V9 surrounding scrubland')
pos=gt.nodes.new('ShaderNodeNewGeometry')
def noise(scale,detail=6,rough=.55):
 n=gt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough
 gt.links.new(pos.outputs['Position'],n.inputs['Vector']);return n
def ramp_of(src,stops):
 r=gt.nodes.new('ShaderNodeValToRGB');e=r.color_ramp.elements
 e[0].position,e[0].color=stops[0][0],(*stops[0][1],1);e[1].position,e[1].color=stops[-1][0],(*stops[-1][1],1)
 for p,c in stops[1:-1]:e.new(p).color=(*c,1)
 gt.links.new(src,r.inputs['Fac']);return r
def mixc(a,b,f,blend='MIX'):
 m=gt.nodes.new('ShaderNodeMix');m.data_type='RGBA';m.blend_type=blend
 for sock,val in (('A',a),('B',b),('Factor',f)):
  if isinstance(val,(int,float)):m.inputs[sock].default_value=val
  elif isinstance(val,tuple):m.inputs[sock].default_value=(*val,1)
  else:gt.links.new(val,m.inputs[sock])
 return m.outputs['Result']
# Field parcels: each Voronoi cell gets its own dry-season tone.
vor=gt.nodes.new('ShaderNodeTexVoronoi');vor.inputs['Scale'].default_value=.0065;vor.inputs['Randomness'].default_value=.85
warp=noise(.02,3);wv=gt.nodes.new('ShaderNodeVectorMath');wv.operation='MULTIPLY_ADD';wv.inputs[1].default_value=(18,18,0)
gt.links.new(warp.outputs['Color'],wv.inputs[0]);gt.links.new(pos.outputs['Position'],wv.inputs[2]);gt.links.new(wv.outputs[0],vor.inputs['Vector'])
sep=gt.nodes.new('ShaderNodeSeparateColor');gt.links.new(vor.outputs['Color'],sep.inputs[0])
parcel=ramp_of(sep.outputs[0],[(0,(.16,.12,.07)),(.3,(.22,.18,.1)),(.55,(.12,.13,.06)),(.8,(.27,.22,.13)),(1,(.18,.15,.09))])
region=noise(.0025,4);tone=ramp_of(region.outputs['Fac'],[(.3,(.8,.78,.74)),(.7,(1.12,1.08,1.0))])
base=mixc(parcel.outputs['Color'],tone.outputs['Color'],1.0,'MULTIPLY')
# Scrub and shrubs: dark speckle at metre scale, thinned by a regional mask.
shrub=noise(.55,2,.4);shr=ramp_of(shrub.outputs['Fac'],[(.58,(0,0,0)),(.66,(1,1,1))])
dens=noise(.01,3);dm=ramp_of(dens.outputs['Fac'],[(.35,(0,0,0)),(.7,(.85,.85,.85))])
sf=mixc(shr.outputs['Color'],dm.outputs['Color'],1.0,'MULTIPLY')
col=mixc(base,(.045,.055,.025),sf)
# Fine soil grain.
grain=noise(6,2);gr=ramp_of(grain.outputs['Fac'],[(.35,(.86,.86,.86)),(.65,(1.08,1.08,1.08))])
col=mixc(col,gr.outputs['Color'],1.0,'MULTIPLY')
# Aerial haze: blend to the horizon colour with distance from camera.
cam=gt.nodes.new('ShaderNodeCameraData');haze=gt.nodes.new('ShaderNodeMapRange');haze.inputs['From Min'].default_value=1100;haze.inputs['From Max'].default_value=6500
haze.inputs['To Max'].default_value=.42;gt.links.new(cam.outputs['View Distance'],haze.inputs['Value'])
col=mixc(col,(.4,.47,.56),haze.outputs[0])
gt.links.new(col,gp.inputs['Base Color'])
gp.inputs['Roughness'].default_value=.96
bpy.ops.mesh.primitive_plane_add(size=9000,location=(170,113,-.035));plane=bpy.context.object;plane.name='V9 | Surrounding landscape';plane.data.materials.append(ground)
# The site's own lawns: give the flat meadow colour natural variation.
for m in bpy.data.materials:
 if not m.name.startswith('V7 meadow') or not m.use_nodes:continue
 t=m.node_tree;p=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not p or p.inputs['Base Color'].is_linked:continue
 g=t.nodes.new('ShaderNodeNewGeometry');a=t.nodes.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=.08;a.inputs['Detail'].default_value=8
 b=t.nodes.new('ShaderNodeTexNoise');b.inputs['Scale'].default_value=1.6;b.inputs['Detail'].default_value=3
 for n in (a,b):t.links.new(g.outputs['Position'],n.inputs['Vector'])
 r=t.nodes.new('ShaderNodeValToRGB');e=r.color_ramp.elements;e[0].color=(.07,.09,.035,1);e[1].color=(.2,.22,.09,1);e.new(.45).color=(.11,.14,.05,1)
 mm=t.nodes.new('ShaderNodeMath');mm.operation='MULTIPLY_ADD';mm.inputs[1].default_value=.3
 t.links.new(b.outputs['Fac'],mm.inputs[0]);t.links.new(a.outputs['Fac'],mm.inputs[2]);t.links.new(mm.outputs[0],r.inputs['Fac']);t.links.new(r.outputs['Color'],p.inputs['Base Color'])
 p.inputs['Roughness'].default_value=.93

# 6. Hall floor: sealed concrete with wear, using the local Poly Haven concrete set.
floor,ft,fp=node_mat('V9 sealed process-hall concrete')
geo=ft.nodes.new('ShaderNodeNewGeometry');mp=ft.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(.31,.31,.31)
ft.links.new(geo.outputs['Position'],mp.inputs['Vector'])
def img(fn,colour=True):
 n=ft.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(TEX/fn),check_existing=True)
 if not colour:n.image.colorspace_settings.name='Non-Color'
 n.projection='BOX';n.projection_blend=.2;ft.links.new(mp.outputs[0],n.inputs['Vector']);return n
diff=img('concrete_floor_02_diff_2k.jpg');rough=img('concrete_floor_02_rough_2k.jpg',False);nor=img('concrete_floor_02_nor_gl_2k.jpg',False)
tint=ft.nodes.new('ShaderNodeMix');tint.data_type='RGBA';tint.blend_type='MULTIPLY';tint.inputs['Factor'].default_value=.55
tint.inputs['B'].default_value=(.74,.77,.74,1);ft.links.new(diff.outputs['Color'],tint.inputs['A'])
wear=ft.nodes.new('ShaderNodeTexNoise');wear.inputs['Scale'].default_value=.06;wear.inputs['Detail'].default_value=6;ft.links.new(geo.outputs['Position'],wear.inputs['Vector'])
dark=ft.nodes.new('ShaderNodeMix');dark.data_type='RGBA';dark.blend_type='MULTIPLY';ft.links.new(wear.outputs['Fac'],dark.inputs['Factor'])
dark.inputs['B'].default_value=(.82,.82,.8,1);ft.links.new(tint.outputs['Result'],dark.inputs['A']);ft.links.new(dark.outputs['Result'],fp.inputs['Base Color'])
rr=ft.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.16;rr.inputs['To Max'].default_value=.5
rw=ft.nodes.new('ShaderNodeMath');rw.operation='MULTIPLY_ADD';rw.inputs[1].default_value=.6;ft.links.new(rough.outputs['Color'],rw.inputs[0]);ft.links.new(wear.outputs['Fac'],rw.inputs[2])
ft.links.new(rw.outputs[0],rr.inputs['Value']);ft.links.new(rr.outputs[0],fp.inputs['Roughness'])
nm=ft.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.35;ft.links.new(nor.outputs['Color'],nm.inputs['Color']);ft.links.new(nm.outputs['Normal'],fp.inputs['Normal'])
fl=bpy.data.objects['HHM  /  CHEMICAL REFINING floor'];fl.data.materials.clear();fl.data.materials.append(floor)

# 7. Stainless and painted equipment: break up perfectly uniform reflections.
def vary(m,lo,hi,scale,aniso=0.0):
 t=m.node_tree;p=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not p or p.inputs['Roughness'].is_linked:return False
 g=t.nodes.new('ShaderNodeNewGeometry');n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=7;n.inputs['Roughness'].default_value=.62
 t.links.new(g.outputs['Position'],n.inputs['Vector'])
 r=t.nodes.new('ShaderNodeMapRange');r.inputs['To Min'].default_value=lo;r.inputs['To Max'].default_value=hi;t.links.new(n.outputs['Fac'],r.inputs['Value']);t.links.new(r.outputs[0],p.inputs['Roughness'])
 if aniso and 'Anisotropic' in p.inputs:p.inputs['Anisotropic'].default_value=aniso
 return True
seen=set();changed=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render:continue
 lo,hi=bbox(o)
 if not(HALL[0]<(lo[0]+hi[0])/2<HALL[1] and HALL[2]<(lo[1]+hi[1])/2<HALL[3]):continue
 for slot in o.material_slots:
  m=slot.material
  if not m or m.name in seen or not m.use_nodes or m is floor:continue
  seen.add(m.name);p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
  if not p:continue
  met=p.inputs['Metallic'].default_value;r=p.inputs['Roughness'].default_value
  if met>.5 and vary(m,max(.12,r-.06),r+.14,3.5,.35):changed.append(m.name)
  elif met<=.5 and r<.75 and vary(m,max(.2,r-.08),min(.9,r+.12),1.2):changed.append(m.name)
print('PASS varied materials',len(changed))

# 8. Working clutter in the eye-level frame: drums on pallets and IBC totes, at real dimensions.
FLOOR=1.0
props=bpy.data.collections.new('V9 | Refining working clutter');s.collection.children.link(props)
def pmat(name,color,metal,rough,noise_scale=0,extra=None):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF']
 p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if extra:extra(m,p)
 if noise_scale:vary(m,max(.08,rough-.12),min(1,rough+.18),noise_scale)
 return m
def hdpe(m,p):
 p.inputs['Transmission Weight'].default_value=.35;p.inputs['Subsurface Weight'].default_value=.4;p.inputs['Subsurface Radius'].default_value=(.4,.4,.35)
drum_blue=pmat('V9 drum blue enamel',(.015,.085,.3),.35,.42,6)
drum_lid=pmat('V9 drum lid steel',(.55,.56,.57),1,.38,8)
wood=pmat('V9 pallet pine',(.33,.22,.12),0,.82,2)
galv=pmat('V9 galvanised cage',(.62,.63,.62),1,.34,5)
tank=pmat('V9 IBC HDPE',(.82,.82,.78),0,.42,0,hdpe)
liquid=pmat('V9 IBC contents',(.18,.15,.07),0,.2)
def put(o,mat):
 for c in o.users_collection:c.objects.unlink(o)
 props.objects.link(o);o.data.materials.clear();o.data.materials.append(mat)
 for f in o.data.polygons:f.use_smooth=True
 return o
def cube(name,loc,dims,mat,rot=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dims;o.rotation_euler.z=rot
 b=o.modifiers.new('bevel','BEVEL');b.width=min(dims)*.12;b.segments=2;return put(o,mat)
def cyl(name,loc,r,h,mat,v=40,axis='Z'):
 bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=h,location=loc);o=bpy.context.object;o.name=name
 if axis=='X':o.rotation_euler.y=math.pi/2
 if axis=='Y':o.rotation_euler.x=math.pi/2
 b=o.modifiers.new('bevel','BEVEL');b.width=min(r,h)*.06;b.segments=2;b.limit_method='ANGLE';return put(o,mat)
def local(c,a,x,y):return (c[0]+x*math.cos(a)-y*math.sin(a),c[1]+x*math.sin(a)+y*math.cos(a))
def pallet(c,a):
 for i,y in enumerate((-.45,0,.45)):cube('V9 | Pallet stringer',(*local(c,a,0,y),FLOOR+.05),(1.2,.1,.1),wood,a)
 for x in (-.55,-.33,-.11,.11,.33,.55):cube('V9 | Pallet deck board',(*local(c,a,x,0),FLOOR+.12),(.14,1.0,.022),wood,a)
def drum(p,base=FLOOR+.144):
 cyl('V9 | 200 L steel drum',(p[0],p[1],base+.44),.292,.88,drum_blue)
 for z in (.29,.59):
  bpy.ops.mesh.primitive_torus_add(major_radius=.296,minor_radius=.012,location=(p[0],p[1],base+z));put(bpy.context.object,drum_blue).name='V9 | Drum rolling hoop'
 cyl('V9 | Drum lid',(p[0],p[1],base+.885),.285,.012,drum_lid)
 cyl('V9 | Drum bung',(p[0]+.17,p[1]+.05,base+.895),.03,.02,drum_lid,16)
def drum_pallet(c,a,n=4):
 pallet(c,a)
 for i,(x,y) in enumerate(((-.3,-.25),(.3,-.25),(-.3,.25),(.3,.25))[:n]):drum(local(c,a,x,y))
def ibc(c,a,fill=.62):
 cube('V9 | IBC steel base',(*c,FLOOR+.07),(1.2,1.0,.14),galv,a)
 cube('V9 | IBC HDPE bottle',(*c,FLOOR+.14+.5),(1.12,.94,.98),tank,a)
 cube('V9 | IBC contents',(*c,FLOOR+.14+.03+fill*.46),(1.08,.9,fill*.92),liquid,a)
 for x in (-.58,-.29,0,.29,.58):
  for y in (-.49,.49):cyl('V9 | IBC cage bar',(*local(c,a,x,y),FLOOR+.14+.52),.011,1.04,galv,8)
 for z in (.3,.62,1.0):
  for y in (-.49,.49):
   o=cyl('V9 | IBC cage rail',(*local(c,a,0,y),FLOOR+.14+z),.011,1.18,galv,8,'X');o.rotation_euler.z=a
  for x in (-.58,.58):
   o=cyl('V9 | IBC cage rail',(*local(c,a,x,0),FLOOR+.14+z),.011,.98,galv,8,'Y');o.rotation_euler.z=a
 cyl('V9 | IBC filler cap',(*c,FLOOR+1.15),.075,.05,drum_lid,24)
drum_pallet((46.6,107.2),.36)
drum_pallet((45.6,108.9),.33,3)
ibc((44.6,111.7),.36);ibc((43.5,112.6),.34,.4);ibc((45.9,112.9),.38,.8)
print('PASS clutter objects',len(props.objects))

# 9. Camera response: filmic, slightly contrasted, as a real exposure would be.
s.view_settings.view_transform='AgX'
try:s.view_settings.look='AgX - Medium High Contrast'
except Exception:
 try:s.view_settings.look='Medium High Contrast'
 except Exception:pass
s.view_settings.exposure=-.35
print('PASS refining realism pass complete',flush=True)
