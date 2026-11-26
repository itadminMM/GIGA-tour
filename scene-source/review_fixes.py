"""Fixes from the first independent review, applied after refining_pass.py.

- Removes stray assets inherited from v4/v6: the modular-pipe library standing in the hall as a floating cluster,
  the vapour-recovery piping (its header ended in mid-air), and finned motor housings left without their motors.
- Adds a concrete forecourt and ramp so the entrance no longer opens onto grass from a floating plinth.
- Adds grime, run-off and wear so vessels and wall panels stop reading as spotless CG.
"""
import bpy,bmesh,re
from mathutils import Vector

s=bpy.context.scene
def inside(p):return 32<p.x<128 and 87<p.y<203
def hide(o):o.hide_render=True;o.hide_viewport=True
def centre(o):return sum((o.matrix_world@Vector(c) for c in o.bound_box),Vector())/8

removed=[]
for o in s.objects:
 if o.hide_render:continue
 lib=o.instance_collection.name if o.instance_type=='COLLECTION' and o.instance_collection else ''
 if lib=='LIBRARY | modular_pipes' and inside(o.matrix_world.translation):hide(o);removed.append(o.name)
 elif o.name.startswith('V4 | motor cooling fin') and inside(centre(o)):hide(o);removed.append(o.name)
 # The vapour-recovery header ends in mid-air, and the vessel lines to it dangle without it: remove the whole system.
 elif o.name.startswith('Closed vapour recovery connection') or re.match(r'CR-\d+ vapour recovery',o.name):hide(o);removed.append(o.name)
print('FIX removed',len(removed),flush=True)

# Forecourt and ramp in front of the portal (portal x 34.5-41.5; threshold top z 1.05, front edge y 84.4).
yard=bpy.data.materials.get('V8 yard concrete') or bpy.data.materials.new('V8 yard concrete')
col=bpy.data.collections.new('V9 | Refining forecourt');s.collection.children.link(col)
def solid(name,verts,faces):
 me=bpy.data.meshes.new(name);bm=bmesh.new();vs=[bm.verts.new(v) for v in verts]
 for f in faces:bm.faces.new([vs[i] for i in f])
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);col.objects.link(o);me.materials.append(yard);return o
def box(name,x0,x1,y0,y1,z0,z1):
 v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
 return solid(name,v,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
box('V9 | Refining forecourt slab',30,130,74.7,86.4,.0,.19)
x0,x1,y0,y1,za,zb=33.6,42.4,75.6,84.45,.19,1.05
solid('V9 | Refining entrance ramp',[(x0,y0,za),(x1,y0,za),(x1,y1,za),(x0,y1,za),(x0,y1,zb),(x1,y1,zb)],[(0,1,2,3),(3,2,5,4),(0,3,4),(1,5,2),(0,4,5,1)])
for x in (x0-.12,x1+.12):box('V9 | Ramp kerb',x-.12,x+.12,y0+.4,y1,za,zb+.12)

# Grime and run-off on hall metalwork, and wear on wall panels.
def grime(m,strength,streak=True):
 t=m.node_tree;p=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not p or m.get('v9_grime'):return False
 ao=t.nodes.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=.35;ao.samples=8
 inv=t.nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;t.links.new(ao.outputs['AO'],inv.inputs[1])
 geo=t.nodes.new('ShaderNodeNewGeometry');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(9,9,.55) if streak else (1.4,1.4,1.4)
 t.links.new(geo.outputs['Position'],mp.inputs['Vector'])
 nz=t.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.0;nz.inputs['Detail'].default_value=6;t.links.new(mp.outputs[0],nz.inputs['Vector'])
 nr=t.nodes.new('ShaderNodeMapRange');nr.inputs['From Min'].default_value=.48;nr.inputs['From Max'].default_value=.78;t.links.new(nz.outputs['Fac'],nr.inputs['Value'])
 add=t.nodes.new('ShaderNodeMath');add.operation='ADD';add.use_clamp=True;t.links.new(inv.outputs[0],add.inputs[0]);t.links.new(nr.outputs[0],add.inputs[1])
 k=t.nodes.new('ShaderNodeMath');k.operation='MULTIPLY';k.inputs[1].default_value=strength;t.links.new(add.outputs[0],k.inputs[0])
 bc=p.inputs['Base Color'];src=bc.links[0].from_socket if bc.is_linked else None
 mix=t.nodes.new('ShaderNodeMix');mix.data_type='RGBA';mix.blend_type='MULTIPLY';mix.inputs['B'].default_value=(.42,.4,.36,1)
 if src:t.links.new(src,mix.inputs['A'])
 else:mix.inputs['A'].default_value=bc.default_value[:]
 t.links.new(k.outputs[0],mix.inputs['Factor']);t.links.new(mix.outputs['Result'],bc)
 rr=p.inputs['Roughness'];rsrc=rr.links[0].from_socket if rr.is_linked else None
 radd=t.nodes.new('ShaderNodeMath');radd.operation='MULTIPLY_ADD';radd.inputs[1].default_value=.35;radd.use_clamp=True
 t.links.new(k.outputs[0],radd.inputs[0])
 if rsrc:t.links.new(rsrc,radd.inputs[2])
 else:radd.inputs[2].default_value=rr.default_value
 t.links.new(radd.outputs[0],rr);m['v9_grime']=True;return True
done=set();n=0
for o in s.objects:
 if o.type!='MESH' or o.hide_render or not inside(centre(o)):continue
 wall=o.name.startswith('HHM  /  CHEMICAL REFINING') and 'wall' in o.name
 for sl in o.material_slots:
  m=sl.material
  if not m or not m.use_nodes or m.name in done or m.name.startswith('V9 '):continue
  p=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
  if not p:continue
  if wall:done.add(m.name);n+=grime(m,.32,False)
  elif p.inputs['Metallic'].default_value>.5:done.add(m.name);n+=grime(m,.42)
print('FIX grimed materials',n,flush=True)
