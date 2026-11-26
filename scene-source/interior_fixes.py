"""Fixes from the third independent review (interior realism), applied after campus_fixes.py.

- R&D: removes the numeric readout that floats without a mount.
- QA/QC: removes the process screen that floats above the bench without a stand.
- Mechanical: caps the open front ends of the three dust-extraction mains with flanged end caps.
- Mechanical: stages drums and IBC totes beside the shredder line.
- Warehousing: rack shelves read as orange beams with galvanised wire decking instead of solid slabs, and the carton
  loads sit on visible timber pallets (slatted bottom band).
"""
import bpy,math,bmesh
from mathutils import Vector

s=bpy.context.scene
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return [min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]
def centre(o):lo,hi=bbox(o);return Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2))
def hide(o):o.hide_render=True;o.hide_viewport=True

# 1-2. Floating readout (R&D) and floating screen (QA/QC), with any part sharing their position.
targets=[o for o in s.objects if not o.hide_render and (o.name.startswith('V4 | Numeric readout') or o.name=='V6 | readable process interface.089')]
anchors=[centre(o) for o in targets]
gone=[]
for o in s.objects:
 if o.hide_render or o.type not in {'MESH','FONT','CURVE'}:continue
 c=centre(o)
 if o in targets or any((c-a).length<.6 and max(o.dimensions)<3.5 for a in anchors):hide(o);gone.append(o.name)
print('INTERIOR floating items removed',gone,flush=True)

# 3. End caps on the dust-extraction mains' open front ends.
steel=next((m for m in bpy.data.materials if m.name.startswith('V9 galvanised')),None) or bpy.data.materials.new('V9 galvanised cage')
caps=bpy.data.collections.get('V9 | Duct end caps') or bpy.data.collections.new('V9 | Duct end caps')
if caps.name not in s.collection.children:s.collection.children.link(caps)
def disc(name,loc,r,depth):
 me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=40,radius1=r,radius2=r,depth=depth)
 bm.to_mesh(me);bm.free();o=bpy.data.objects.new(name,me);caps.objects.link(o);me.materials.append(steel)
 o.location=loc;o.rotation_euler.x=math.pi/2
 for f in me.polygons:f.use_smooth=True
 return o
n=0
for o in s.objects:
 if o.hide_render or not o.name.startswith('Dust extraction main'):continue
 lo,hi=bbox(o);x=(lo[0]+hi[0])/2;z=hi[2]-.5;y=lo[1]
 disc('V9 | Duct end cap',(x,y-.03,z),.5,.06);disc('V9 | Duct end flange',(x,y+.06,z),.62,.05);n+=1
print('INTERIOR duct ends capped',n,flush=True)

# 4a. Rack shelves: faces pointing sideways are the orange step beams, horizontal faces are galvanised wire decking.
rack=bpy.data.materials.new('V9 pallet rack beam and decking');rack.use_nodes=True;t=rack.node_tree;p=t.nodes['Principled BSDF']
geo=t.nodes.new('ShaderNodeNewGeometry');sn=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(geo.outputs['Normal'],sn.inputs[0])
ab=t.nodes.new('ShaderNodeMath');ab.operation='ABSOLUTE';t.links.new(sn.outputs['Z'],ab.inputs[0])
flat=t.nodes.new('ShaderNodeMath');flat.operation='GREATER_THAN';flat.inputs[1].default_value=.5;t.links.new(ab.outputs[0],flat.inputs[0])
grid=t.nodes.new('ShaderNodeTexBrick');grid.inputs['Scale'].default_value=1;grid.inputs['Mortar Size'].default_value=.006
grid.inputs['Brick Width'].default_value=.05;grid.inputs['Row Height'].default_value=.1;grid.offset=0
grid.inputs['Color1'].default_value=(.08,.085,.09,1);grid.inputs['Color2'].default_value=(.1,.105,.11,1);grid.inputs['Mortar'].default_value=(.55,.57,.58,1)
t.links.new(geo.outputs['Position'],grid.inputs['Vector'])
mix=t.nodes.new('ShaderNodeMix');mix.data_type='RGBA';mix.inputs['A'].default_value=(.75,.24,.03,1)
t.links.new(flat.outputs[0],mix.inputs['Factor']);t.links.new(grid.outputs['Color'],mix.inputs['B']);t.links.new(mix.outputs['Result'],p.inputs['Base Color'])
met=t.nodes.new('ShaderNodeMath');met.operation='MULTIPLY';met.inputs[1].default_value=.85;t.links.new(flat.outputs[0],met.inputs[0]);t.links.new(met.outputs[0],p.inputs['Metallic'])
p.inputs['Roughness'].default_value=.42
shelves=0
for o in s.objects:
 if o.type=='MESH' and not o.hide_render and o.name.startswith('Pallet rack shelf'):
  for sl in o.material_slots:sl.link='OBJECT';sl.material=rack
  shelves+=1
print('INTERIOR rack shelves',shelves,flush=True)

# 4b. Carton loads: the bottom 14 cm becomes a slatted timber pallet with dark gaps between deck boards.
carton=next((m for m in bpy.data.materials if m.name.startswith('V9 stretch-wrapped cartons')),None)
if carton and not carton.get('v9_pallet_slats'):
 t=carton.node_tree;p=t.nodes['Principled BSDF'];geo=next(n for n in t.nodes if n.type=='NEW_GEOMETRY')
 src=p.inputs['Base Color'].links[0].from_socket
 sp=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(geo.outputs['Position'],sp.inputs[0])
 sn=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(geo.outputs['Normal'],sn.inputs[0])
 tc=t.nodes.new('ShaderNodeTexCoord');sg=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(tc.outputs['Generated'],sg.inputs[0])
 def m(op,a,b=None):
  n=t.nodes.new('ShaderNodeMath');n.operation=op
  for i,v in enumerate((a,b)):
   if v is None:continue
   if isinstance(v,(int,float)):n.inputs[i].default_value=v
   else:t.links.new(v,n.inputs[i])
  return n.outputs[0]
 band=m('LESS_THAN',sg.outputs['Z'],.078)
 # Gaps between deck boards along whichever horizontal axis lies in the face; blocks at the ends.
 ax=m('ADD',m('MULTIPLY',sp.outputs['X'],m('SUBTRACT',1,m('ABSOLUTE',sn.outputs['X']))),m('MULTIPLY',sp.outputs['Y'],m('ABSOLUTE',sn.outputs['X'])))
 gap=m('GREATER_THAN',m('FRACT',m('DIVIDE',ax,.24)),.62)
 mid=m('LESS_THAN',m('ABSOLUTE',m('SUBTRACT',sg.outputs['Z'],.04)),.022)
 dark=m('MULTIPLY',band,m('MULTIPLY',gap,mid))
 wood=t.nodes.new('ShaderNodeMix');wood.data_type='RGBA';wood.inputs['B'].default_value=(.36,.25,.14,1)
 t.links.new(band,wood.inputs['Factor']);t.links.new(src,wood.inputs['A'])
 hole=t.nodes.new('ShaderNodeMix');hole.data_type='RGBA';hole.inputs['B'].default_value=(.015,.012,.01,1)
 t.links.new(dark,hole.inputs['Factor']);t.links.new(wood.outputs['Result'],hole.inputs['A']);t.links.new(hole.outputs['Result'],p.inputs['Base Color'])
 carton['v9_pallet_slats']=True
 print('INTERIOR pallet slats added',flush=True)
# 5. Mechanical: material staged beside the shredder line (the refining hall's drums and IBC totes, instanced),
# so the eye-level frame is not dominated by empty floor.
clutter=bpy.data.collections.get('V9 | Refining working clutter')
if clutter and not bpy.data.objects.get('V9 | Mechanical staged material'):
 clutter.instance_offset=(45,110,0)
 inst=bpy.data.objects.new('V9 | Mechanical staged material',None);s.collection.objects.link(inst)
 inst.instance_type='COLLECTION';inst.instance_collection=clutter;inst.location=(-66,1.5,0);inst.rotation_euler.z=math.radians(-35)
 print('INTERIOR mechanical staging added',flush=True)
print('INTERIOR fixes complete',flush=True)
