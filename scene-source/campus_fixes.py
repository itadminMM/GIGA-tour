"""Realism pass for the five other campus destinations, applied after review_fixes_2.py.

The same treatment the refining hall received:
- Opens entrances still covered by a full-height cladding sheet (mechanical, warehousing, QA/QC), keeping the sheet above the portal head.
- Removes the stylised staff, seated operators and forklift drivers from every destination, so close frames do not read as toys.
- Adds a concrete forecourt and ramp in front of each factory-style entrance that meets the road at grade.
- Gives hall metalwork grime and per-object finish variation.
- Turns the warehouse's plain white blocks into stretch-wrapped cartons on timber pallets.
- Opens the administration building's automatic entrance doors.
"""
import bpy,bmesh,re
from mathutils import Vector,Matrix
from pathlib import Path

s=bpy.context.scene
HERE=Path(__file__).resolve().parent if '__file__' in globals() else Path('.')
# name: (x0, x1, y0, y1), portal (centre x, front y, width, head z) or None
BUILDINGS={
 'R&D':((68,152),(-116,-74),(141.0,-116.0,4.2,5.2)),
 'QA/QC':((90.5,129.5),(-46,-4),(126.0,-46.0,3.0,5.2)),
 'Mechanical':((-149.5,-10.5),(-26,86),(-63.0,-26.0,7.0,7.0)),
 'Warehousing':((-151.5,-12.5),(-137.5,-52.5),(-69.0,-137.5,7.0,7.0)),
 'Administration':((-7,77),(-176,-134),None),
}
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return [min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]
def centre(o):lo,hi=bbox(o);return Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2))
def inside(p,b,margin=0):(x0,x1),(y0,y1)=b[0],b[1];return x0-margin<p.x<x1+margin and y0-margin<p.y<y1+margin
def hide(o):o.hide_render=True;o.hide_viewport=True

# 1. Entrances: a cladding sheet the width of the portal that runs below the portal head is cut back to the head.
opened=[]
for name,(bx,by,portal) in BUILDINGS.items():
 if not portal:continue
 px,fy,pw,head=portal
 for o in list(s.objects):
  if o.hide_render or o.type!='MESH' or not o.name.startswith('V5 |') or 'wall' not in o.name:continue
  lo,hi=bbox(o)
  if abs(lo[1]-fy)>.8 or hi[0]<px-pw/2+.2 or lo[0]>px+pw/2-.2 or (hi[0]-lo[0])>pw+.6 or lo[2]>=head-.05:continue
  top=hi[2];k=(top-(head+.05))/(top-lo[2])
  if k>0:
   head_sheet=o.copy();s.collection.objects.link(head_sheet);head_sheet.name=o.name+' | portal head'
   head_sheet.matrix_world=Matrix.Translation((0,0,top))@Matrix.Diagonal((1,1,k,1))@Matrix.Translation((0,0,-top))@o.matrix_world
  hide(o);opened.append(o.name)
print('CAMPUS entrances opened',opened,flush=True)

# 2. People: stylised figures removed from every destination.
PEOPLE=re.compile(r'^(V6 \| (Scanned|Safety helmet|Helmet brim|PPE)|Operator \| seated|Forklift driver)')
gone=0
for o in s.objects:
 if o.hide_render:continue
 in_people=any(c.name in ('V6 | Scanned staff','V3 | Administration | people finish') for c in o.users_collection)
 if (in_people or PEOPLE.match(o.name)) and any(inside(centre(o),(b[0],b[1]),2) for b in BUILDINGS.values()):hide(o);gone+=1
print('CAMPUS people removed',gone,flush=True)

# 3. Forecourt and ramp where an entrance meets the road at grade (threshold top z 1.05 = hall floor).
yard=bpy.data.materials.get('V8 yard concrete') or bpy.data.materials.new('V8 yard concrete')
col=bpy.data.collections.get('V9 | Campus forecourts') or bpy.data.collections.new('V9 | Campus forecourts')
if col.name not in s.collection.children:s.collection.children.link(col)
def solid(name,verts,faces):
 me=bpy.data.meshes.new(name);bm=bmesh.new();vs=[bm.verts.new(v) for v in verts]
 for f in faces:bm.faces.new([vs[i] for i in f])
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);col.objects.link(o);me.materials.append(yard);return o
def slab(name,x0,x1,y0,y1,z0,z1):
 v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
 return solid(name,v,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
for name in ('R&D','QA/QC','Mechanical'):
 px,fy,pw,head=BUILDINGS[name][2]
 slab(f'V9 | {name} forecourt slab',px-pw/2-4,px+pw/2+4,fy-9.6,fy-.3,0,.19)
 x0,x1,y0,y1=px-pw/2-.6,px+pw/2+.6,fy-8.8,fy-.3
 solid(f'V9 | {name} entrance ramp',[(x0,y0,.19),(x1,y0,.19),(x1,y1,.19),(x0,y1,.19),(x0,y1,1.05),(x1,y1,1.05)],[(0,1,2,3),(3,2,5,4),(0,3,4),(1,5,2),(0,4,5,1)])
print('CAMPUS forecourts added',flush=True)

# 4. Hall metalwork: grime (from review_fixes.py) and per-object finish variation.
g={'bpy':bpy,'__file__':str(HERE/'review_fixes.py')};src=(HERE/'review_fixes.py').read_text()
exec(src[src.index('def grime'):src.index('done=set()')],g);grime=g['grime']
def vary(m):
 t=m.node_tree;p=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not p or m.get('v9_vary_object'):return False
 info=t.nodes.new('ShaderNodeObjectInfo')
 tone=t.nodes.new('ShaderNodeMapRange');tone.inputs['To Min'].default_value=.93;tone.inputs['To Max'].default_value=1.05;t.links.new(info.outputs['Random'],tone.inputs['Value'])
 rgb=t.nodes.new('ShaderNodeCombineColor');[t.links.new(tone.outputs[0],rgb.inputs[i]) for i in range(3)]
 bc=p.inputs['Base Color'];src_=bc.links[0].from_socket if bc.is_linked else None
 mul=t.nodes.new('ShaderNodeMix');mul.data_type='RGBA';mul.blend_type='MULTIPLY';mul.inputs['Factor'].default_value=1
 if src_:t.links.new(src_,mul.inputs['A'])
 else:mul.inputs['A'].default_value=bc.default_value[:]
 t.links.new(rgb.outputs[0],mul.inputs['B']);t.links.new(mul.outputs['Result'],bc);m['v9_vary_object']=True;return True
seen=set();n=0
for o in s.objects:
 if o.type!='MESH' or o.hide_render or not any(inside(centre(o),(b[0],b[1])) for b in BUILDINGS.values()):continue
 for sl in o.material_slots:
  m=sl.material
  if not m or not m.use_nodes or m.name in seen or m.name.startswith('V9 '):continue
  seen.add(m.name);p=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
  if p and p.inputs['Metallic'].default_value>.5:n+=bool(grime(m,.38));vary(m)
print('CAMPUS metal materials treated',n,flush=True)

# 5. Warehouse stock: stacked brown cartons on timber pallets, stretch-wrapped, instead of plain white blocks.
# Carton seams are drawn from world position on each face's two in-plane axes; each carton gets its own kraft tone.
carton=bpy.data.materials.new('V9 stretch-wrapped cartons on pallet');carton.use_nodes=True;t=carton.node_tree;p=t.nodes['Principled BSDF']
geo=t.nodes.new('ShaderNodeNewGeometry');tc=t.nodes.new('ShaderNodeTexCoord')
SIZE=(.6,.4,.45);W=.012
def math(op,a,b=None,clamp=False):
 n=t.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
 for i,v in enumerate((a,b)):
  if v is None:continue
  if isinstance(v,(int,float)):n.inputs[i].default_value=v
  else:t.links.new(v,n.inputs[i])
 return n.outputs[0]
sp=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(geo.outputs['Position'],sp.inputs[0])
sn=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(geo.outputs['Normal'],sn.inputs[0])
lines=None
for axis,size in zip(('X','Y','Z'),SIZE):
 u=math('DIVIDE',sp.outputs[axis],size);fr=math('FRACT',math('ADD',u,.5));dist=math('MULTIPLY',math('ABSOLUTE',math('SUBTRACT',fr,.5)),size)
 line=math('LESS_THAN',dist,W);inplane=math('SUBTRACT',1,math('ABSOLUTE',sn.outputs[axis]))
 m=math('MULTIPLY',line,math('GREATER_THAN',inplane,.5))
 lines=m if lines is None else math('MAXIMUM',lines,m)
cell=t.nodes.new('ShaderNodeVectorMath');cell.operation='DIVIDE';cell.inputs[1].default_value=SIZE;t.links.new(geo.outputs['Position'],cell.inputs[0])
fl=t.nodes.new('ShaderNodeVectorMath');fl.operation='FLOOR';t.links.new(cell.outputs[0],fl.inputs[0])
wn=t.nodes.new('ShaderNodeTexWhiteNoise');wn.noise_dimensions='3D';t.links.new(fl.outputs[0],wn.inputs['Vector'])
kraft=t.nodes.new('ShaderNodeValToRGB');e=kraft.color_ramp.elements;e[0].color=(.30,.19,.10,1);e[1].color=(.46,.32,.18,1);e.new(.6).color=(.40,.27,.14,1)
t.links.new(wn.outputs['Value'],kraft.inputs['Fac'])
seam=t.nodes.new('ShaderNodeMix');seam.data_type='RGBA';seam.inputs['B'].default_value=(.13,.08,.04,1);t.links.new(lines,seam.inputs['Factor']);t.links.new(kraft.outputs['Color'],seam.inputs['A'])
sg=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(tc.outputs['Generated'],sg.inputs[0])
base=math('LESS_THAN',sg.outputs['Z'],.08)
wood=t.nodes.new('ShaderNodeMix');wood.data_type='RGBA';wood.inputs['B'].default_value=(.24,.16,.09,1);t.links.new(base,wood.inputs['Factor']);t.links.new(seam.outputs['Result'],wood.inputs['A'])
t.links.new(wood.outputs['Result'],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.7
for k,v in (('Coat Weight',.35),('Coat Roughness',.22)):
 try:p.inputs[k].default_value=v
 except KeyError:pass
cartons=0
for o in s.objects:
 if o.type=='MESH' and not o.hide_render and o.name.startswith('Contained material pallet'):
  # Object-linked slots: these blocks share their mesh with wall panels elsewhere, which must keep their own material.
  for sl in o.material_slots:sl.link='OBJECT';sl.material=carton
  for m in list(o.modifiers):
   if m.name=='soft bag edges':o.modifiers.remove(m)
  cartons+=1
print('CAMPUS carton loads',cartons,flush=True)

# 6. Administration: the automatic entrance doors stand open for the visit.
for o in s.objects:
 if o.name.startswith('LIVE | automatic entrance door') and not o.hide_render:hide(o)
print('CAMPUS fixes complete',flush=True)
