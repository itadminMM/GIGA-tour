"""Lighting pass for the six interiors, applied after interior_fixes.py.

Each interior was lit mostly by one large, invisible fill light, which makes rooms bright but shadowless and flat.
This pass lights them from their fixtures instead:
- one area light under every ceiling fixture's emissive diffuser or lens, sized to it, slightly warm-neutral (about 4000 K),
  so benches, desks, racks and machines cast soft shadows and floors get light pools;
- the large fill light is reduced to a faint bounce;
- the stylised practical lights added in earlier versions are replaced.
Light output scales with fixture area and mounting height (taller halls use stronger high-bay fittings).
"""
import bpy,re,math
from mathutils import Vector

s=bpy.context.scene
BUILDINGS={
 'research':((68,152),(-116,-74),1.0,11.0,'R&D interior fill'),
 'quality':((90.5,129.5),(-46,-4),1.0,11.0,'QA/QC interior fill'),
 'people':((-7,77),(-176,-134),1.1,21.0,'Operations & People interior fill'),
 'mechanical':((-149.5,-10.5),(-26,86),1.0,20.0,'Mechanical Processing interior fill'),
 'chemical':((32,128),(87,203),1.0,26.0,'Chemical Processing interior fill'),
 'warehouse':((-151.5,-12.5),(-137.5,-52.5),1.0,16.0,'Warehousing interior fill'),
}
FIXTURE=re.compile(r'(recessed light panel|diffuser|luminaire|high bay|sealed lens|troffer|downlight|light strip|light panel|panel light|linear light|lamp lens|ceiling light)',re.I)
SCREEN=re.compile(r'(screen|monitor|display|lcd|interface|hmi|tv|video wall|mint)',re.I)
FILL_KEEP=.06         # share of the old fill light kept as bounce
W_PER_M2=170          # radiant watts per m² of diffuser at a 3 m mounting height
# Per-building output, tuned on probe frames to a mean display brightness of about 85-100/255 at the shared interior
# exposure: the labs and control room have large, close fittings; the tall halls need stronger high bays.
GAIN={'research':2.5,'quality':.25,'people':.4,'mechanical':6.5,'chemical':2.4,'warehouse':6.0}
# Labs have a suspended ceiling at 5.5 m: fittings above it (the high bays) cannot light the room, and its nine
# recessed panels are far too few for 3,500 m², so the ceiling gets a regular grid of the same panels.
CEILING={'research':5.6,'quality':5.6}
PANEL_GRID=(6.0,5.0)
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def emissive(m):
 if not m or not m.use_nodes:return False
 for n in m.node_tree.nodes:
  if n.type=='EMISSION' and n.inputs['Strength'].default_value>.5:return True
  if n.type=='BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value>.5 and max(n.inputs['Emission Color'].default_value[:3])>.2:return True
 return False
panels=bpy.data.collections.get('V9 | Added ceiling panels') or bpy.data.collections.new('V9 | Added ceiling panels')
if panels.name not in s.collection.children:s.collection.children.link(panels)
for key,z_ceiling in CEILING.items():
 (x0,x1),(y0,y1)=BUILDINGS[key][0],BUILDINGS[key][1]
 existing=[o for o in s.objects if o.name.startswith('Recessed light panel') and not o.hide_render and x0<o.matrix_world.translation.x<x1 and y0<o.matrix_world.translation.y<y1]
 if not existing or any(o.name.startswith('V9 | Added recessed light panel') for o in panels.objects if x0<o.location.x<x1 and y0<o.location.y<y1):continue
 tpl=existing[0];z=tpl.matrix_world.translation.z;added=0
 gx=x0+4
 while gx<x1-3:
  gy=y0+4
  while gy<y1-3:
   if all((Vector((gx,gy))-o.matrix_world.translation.xy).length>2.2 for o in existing):
    q=tpl.copy();q.name='V9 | Added recessed light panel';panels.objects.link(q);q.location=(gx,gy,z);added+=1
   gy+=PANEL_GRID[1]
  gx+=PANEL_GRID[0]
 print('LIGHTING added ceiling panels',key,added,flush=True)
col=bpy.data.collections.get('V9 | Fixture lights') or bpy.data.collections.new('V9 | Fixture lights')
if col.name not in s.collection.children:s.collection.children.link(col)
for o in list(col.objects):bpy.data.objects.remove(o)
summary={}
for key,((x0,x1),(y0,y1),fl,top,fill_name) in BUILDINGS.items():
 n=0;total=0
 for o in s.objects:
  if o.type!='MESH' or o.hide_render:continue
  lo,hi=bbox(o);c=(lo+hi)/2
  if not(x0<c.x<x1 and y0<c.y<y1 and fl+2<c.z<fl+top):continue
  if key in CEILING and c.z>CEILING[key]+.2:continue
  mats=[sl.material for sl in o.material_slots]
  if SCREEN.search(o.name) or not any(emissive(m) for m in mats):continue
  if not(FIXTURE.search(o.name) or any(m and FIXTURE.search(m.name) for m in mats)):continue
  sx,sy=max(hi.x-lo.x,.25),max(hi.y-lo.y,.25)
  if sx*sy>12:continue                       # a glowing ceiling plane, not a fitting
  h=max(c.z-fl,2.5);energy=min(6000,max(35,sx*sy*W_PER_M2*(h/3)**1.35*GAIN[key]))
  d=bpy.data.lights.new(f'V9 fixture {key}','AREA');d.shape='RECTANGLE';d.size=sx;d.size_y=sy
  d.energy=energy;d.color=(1.0,.94,.86);d.spread=math.radians(130)
  try:d.use_shadow=True
  except AttributeError:pass
  L=bpy.data.objects.new(f'V9 | Fixture light | {key}',d);col.objects.link(L);L.location=(c.x,c.y,lo.z-.03)
  n+=1;total+=energy
 for o in s.objects:
  if o.type!='LIGHT':continue
  p=o.matrix_world.translation
  if not(x0<p.x<x1 and y0<p.y<y1):continue
  if o.name.startswith('Practical |'):o.hide_render=True;o.hide_viewport=True
 # The fill is found by name: some are parented to layout roots and do not sit inside their building's footprint.
 fill=bpy.data.objects.get(fill_name)
 if fill and not fill.get('v9_fill_reduced'):fill.data.energy*=FILL_KEEP;fill['v9_fill_reduced']=True
 summary[key]=(n,round(total))
print('LIGHTING fixture lights per building (count, total W):',summary,flush=True)
for o in s.objects:
 if o.type=='LIGHT' and 'interior fill' in o.name:print('LIGHTING fill',o.name,round(o.data.energy),[round(v) for v in o.matrix_world.translation],'reduced' if o.get('v9_fill_reduced') else 'NOT reduced',flush=True)
