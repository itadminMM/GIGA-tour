"""Fixes from the second independent review, applied after review_fixes.py.

- Lighting: slightly warmer high-bay colour and a lower soft fill, so the hall reads less flat and blue. (Narrow beams
  were tried and rejected: they washed the floor out and dulled the stainless.)
- Each vessel gets its own slight finish variation, and the filter press paint gets the same grime as the metalwork.
- The FP-301 nameplate is moved clear of the press head it was cutting into.
- Floor walkway lines become flat, matte painted lines instead of glossy raised strips.
"""
import bpy,math
from mathutils import Vector

s=bpy.context.scene
def inside(p):return 32<p.x<128 and 87<p.y<203
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return [min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]

# Slightly warmer high-bay light; lower even fill.
for o in s.objects:
 if o.type!='LIGHT' or o.hide_render or not inside(o.matrix_world.translation):continue
 d=o.data
 if o.name.startswith('Practical | chemical'):
  d.color=(1.0,.97,.93)
 elif o.name=='Chemical Processing interior fill':d.energy=1100
print('FIX2 lights tuned',flush=True)

# Per-object finish variation on hall metalwork (Object Info random), so identical vessels stop looking cloned.
varied=0
for o in s.objects:
 if o.type!='MESH' or o.hide_render or not inside(o.matrix_world.translation):continue
 for sl in o.material_slots:
  m=sl.material
  if not m or not m.use_nodes or m.get('v9_vary_object'):continue
  t=m.node_tree;p=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
  if not p or p.inputs['Metallic'].default_value<=.5:continue
  info=t.nodes.new('ShaderNodeObjectInfo')
  tone=t.nodes.new('ShaderNodeMapRange');tone.inputs['To Min'].default_value=.93;tone.inputs['To Max'].default_value=1.05;t.links.new(info.outputs['Random'],tone.inputs['Value'])
  rgb=t.nodes.new('ShaderNodeCombineColor');[t.links.new(tone.outputs[0],rgb.inputs[i]) for i in range(3)]
  bc=p.inputs['Base Color'];src=bc.links[0].from_socket if bc.is_linked else None
  mul=t.nodes.new('ShaderNodeMix');mul.data_type='RGBA';mul.blend_type='MULTIPLY';mul.inputs['Factor'].default_value=1
  if src:t.links.new(src,mul.inputs['A'])
  else:mul.inputs['A'].default_value=bc.default_value[:]
  t.links.new(rgb.outputs[0],mul.inputs['B']);t.links.new(mul.outputs['Result'],bc)
  rr=p.inputs['Roughness'];rsrc=rr.links[0].from_socket if rr.is_linked else None
  off=t.nodes.new('ShaderNodeMath');off.operation='MULTIPLY_ADD';off.inputs[1].default_value=.12;off.use_clamp=True
  t.links.new(info.outputs['Random'],off.inputs[0])
  if rsrc:t.links.new(rsrc,off.inputs[2])
  else:off.inputs[2].default_value=rr.default_value-.04
  t.links.new(off.outputs[0],rr);m['v9_vary_object']=True;varied+=1
print('FIX2 per-object variation on',varied,'materials',flush=True)

# Filter press paint: same grime treatment as the metalwork (grime() comes from review_fixes.py when chained,
# otherwise it is loaded here).
if 'grime' not in globals():
 from pathlib import Path
 g={'bpy':bpy,'__file__':__file__};src=(Path(__file__).resolve().parent/'review_fixes.py').read_text()
 exec(src[src.index('def grime'):src.index('done=set()')],g);grime=g['grime']
press=set()
for o in s.objects:
 if o.name.startswith('FP-301') and o.type=='MESH' and not o.hide_render:
  for sl in o.material_slots:
   if sl.material and sl.material.use_nodes:press.add(sl.material)
print('FIX2 press materials grimed',sum(bool(grime(m,.38,True)) for m in press),flush=True)

# Nameplate clear of the head upright it intersected.
plate=bpy.data.objects.get('FP-301 identification plate');head=bpy.data.objects.get('FP-301 frame upright')
if plate and head:
 plo,phi=bbox(plate);hlo,hhi=bbox(head)
 if plo[0]<hhi[0]:plate.location.x+=hhi[0]-plo[0]+.06
 for o in s.objects:  # the plate's lettering travels with it if it is a separate object
  if o is not plate and o.name.startswith('FP-301') and ('text' in o.name.lower() or o.type=='FONT'):
   lo,hi=bbox(o)
   if lo[0]<hhi[0]+.02 and abs((lo[2]+hi[2])/2-(plo[2]+phi[2])/2)<.4:o.location.x+=hhi[0]-plo[0]+.06
 print('FIX2 nameplate moved',flush=True)

# Flat, matte painted walkway lines.
paint=bpy.data.materials.new('V9 walkway line paint');paint.use_nodes=True
pp=paint.node_tree.nodes['Principled BSDF'];pp.inputs['Base Color'].default_value=(.62,.43,.06,1);pp.inputs['Roughness'].default_value=.62
lines=0
for o in s.objects:
 if o.type=='MESH' and not o.hide_render and o.name.startswith(('Chemical pedestrian line','Floor safety lane')) and inside(o.matrix_world.translation):
  lo,hi=bbox(o)
  if hi[2]-lo[2]>.004:o.scale.z*=.004/(hi[2]-lo[2]);o.location.z+=1.003-bbox(o)[0][2]
  for m in o.modifiers:m.show_render=m.type not in {'BEVEL','SOLIDIFY'} and m.show_render
  for sl in o.material_slots:sl.link='OBJECT';sl.material=paint  # object-linked: the line mesh may be shared
  lines+=1
print('FIX2 walkway lines flattened',lines,flush=True)
