"""Automatic interior defect scan: blender -b <v9.blend> -P defect_scan.py [-- building ...]

Reports, per building:
- FLOAT    objects with nothing under them within 4 cm and no wall behind them within 15 cm (floating screens, cabinets, signs)
- MERGE    small objects that sink into each other (a phone inside a screen, a keyboard through a desk)
- CLEAR    screens whose material is see-through
- LIGHTS   the lights that actually illuminate the interior, and the emissive fixtures that have no light source
Ceiling-hung services (lights, ducts, cable trays, pipes, trusses, sprinklers) are expected to float and are skipped.
"""
import bpy,sys,re,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

s=bpy.context.scene
for l in s.view_layers:l.use='Complete' in l.name
# Ray-cast and visibility against the view layer that is actually rendered, not whichever layer happens to be active.
VL=next(l for l in s.view_layers if l.use)
BUILDINGS={
 'research':((68,152),(-116,-74),1.0,11.0),'quality':((90.5,129.5),(-46,-4),1.0,11.0),
 'people':((-7,77),(-176,-134),1.1,21.0),'mechanical':((-149.5,-10.5),(-26,86),1.0,20.0),
 'chemical':((32,128),(87,203),1.0,26.0),'warehouse':((-151.5,-12.5),(-137.5,-52.5),1.0,16.0),
}
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
which=argv or list(BUILDINGS)
HUNG=re.compile(r'(light|lumin|lamp|led|troffer|duct|tray|cable|pipe|truss|purlin|rafter|beam|sprinkler|ceiling|roof|joist|brace|hanger|rod|chain|fan|diffuser|vent|grille|banner|extraction|manifold|header|rail|gantry|crane|hoist|wall|column|pier|slab|floor|glazing|mullion|transom|soffit|bridge|balustrade|stair|tread|handrail|stringer|landing|v9 \| duct)',re.I)
SCREEN=re.compile(r'(screen|monitor|display|lcd|interface|hmi|panel|tv|video wall)',re.I)
dg=VL.depsgraph;dg.update()
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def ray(o,d,dist):
 ok,loc,n,i,obj,m=s.ray_cast(dg,o,d,distance=dist);return (obj,(loc-o).length) if ok else (None,None)
def inside(c,b):(x0,x1),(y0,y1),fl,top=b;return x0<c.x<x1 and y0<c.y<y1 and fl-.2<c.z<fl+top
for key in which:
 b=BUILDINGS[key];fl=b[2]
 objs=[o for o in s.objects if o.type=='MESH' and not o.hide_render and o.visible_get(view_layer=VL)]
 mine=[]
 for o in objs:
  lo,hi=bbox(o);c=(lo+hi)/2
  if inside(c,b):mine.append((o,lo,hi,c))
 print(f'=== {key}: {len(mine)} visible objects',flush=True)
 # FLOAT: nothing supports the object's base (no other object's top at its base, and none it overlaps at its base),
 # and no wall within 15 cm behind it.
 cells={}
 for o,lo,hi,c in mine:
  for gx in range(int(lo.x//2),int(hi.x//2)+1):
   for gy in range(int(lo.y//2),int(hi.y//2)+1):cells.setdefault((gx,gy),[]).append((o,lo,hi))
 floor_hit=lambda c,lo:ray(Vector((c.x,c.y,lo.z+.001)),Vector((0,0,-1)),.06)[1]
 floats=[]
 for o,lo,hi,c in mine:
  size=hi-lo
  if HUNG.search(o.name) or max(size)>12 or lo.z<fl+.03:continue
  fx0,fx1=c.x-size.x*.35,c.x+size.x*.35;fy0,fy1=c.y-size.y*.35,c.y+size.y*.35
  supported=False
  for q,ql,qh in cells.get((int(c.x//2),int(c.y//2)),[]):
   if q is o or qh.x<fx0 or ql.x>fx1 or qh.y<fy0 or ql.y>fy1 or HUNG.search(q.name) or max(qh-ql)>8:continue
   if abs(qh.z-lo.z)<.05 or (ql.z<lo.z-.005 and qh.z>lo.z+.005):supported=True;break
  if supported or floor_hit(c,lo) is not None:continue
  wall=False
  for d in (Vector((1,0,0)),Vector((-1,0,0)),Vector((0,1,0)),Vector((0,-1,0))):
   start=c+Vector((d.x*(size.x/2+.004),d.y*(size.y/2+.004),0))
   if ray(start,d,.15)[0] is not None:wall=True;break
  if wall:continue
  gap=ray(Vector((c.x,c.y,lo.z-.004)),Vector((0,0,-1)),30)[1]
  floats.append((o.name,round(gap,2) if gap else None,[round(v,1) for v in c]))
 for n,g,c in sorted(floats,key=lambda x:-(x[1] or 0))[:80]:print('FLOAT',key,n,'gap',g,'at',c,flush=True)
 # MERGE: small objects interpenetrating
 small=[(o,lo,hi) for o,lo,hi,c in mine if max(hi-lo)<2.5 and not HUNG.search(o.name)]
 trees={}
 def tree(o):
  if o.name not in trees:
   ev=o.evaluated_get(dg);me=ev.to_mesh();me.transform(ev.matrix_world)
   trees[o.name]=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[p.vertices[:] for p in me.polygons]);ev.to_mesh_clear()
  return trees[o.name]
 merges=[]
 for i,(a,alo,ahi) in enumerate(small):
  for bobj,blo,bhi in small[i+1:]:
   if alo.x>bhi.x or blo.x>ahi.x or alo.y>bhi.y or blo.y>ahi.y or alo.z>bhi.z or blo.z>ahi.z:continue
   if a.parent==bobj or bobj.parent==a or a.data==bobj.data:continue
   if not (SCREEN.search(a.name) or SCREEN.search(bobj.name) or re.search(r'phone|keyboard|mouse|handset|tablet',a.name+bobj.name,re.I)):continue
   hits=len(tree(a).overlap(tree(bobj)))
   if hits>12:merges.append((a.name,bobj.name,hits))
 for m in sorted(merges,key=lambda x:-x[2])[:40]:print('MERGE',key,m[0],'<->',m[1],'tri-pairs',m[2],flush=True)
 # CLEAR screens
 seen=set()
 for o,lo,hi,c in mine:
  if not SCREEN.search(o.name):continue
  for sl in o.material_slots:
   m=sl.material
   if not m or m.name in seen or not m.use_nodes:continue
   seen.add(m.name);p=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
   if not p:continue
   tr=p.inputs['Transmission Weight'].default_value;al=p.inputs['Alpha'].default_value
   if tr>.4 or al<.6:print('CLEAR',key,o.name,'material',m.name,'transmission',round(tr,2),'alpha',round(al,2),flush=True)
 # LIGHTS
 ls=[o for o in s.objects if o.type=='LIGHT' and not o.hide_render and inside(o.matrix_world.translation,b)]
 print('LIGHTS',key,len(ls),'lights:',', '.join(f'{o.name} {o.data.type} {round(o.data.energy)}W' for o in ls[:8]),flush=True)
 em={}
 for o,lo,hi,c in mine:
  for sl in o.material_slots:
   m=sl.material
   if not m or not m.use_nodes:continue
   if any((n.type=='EMISSION' and n.inputs['Strength'].default_value>1) or (n.type=='BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value>1 and max(n.inputs['Emission Color'].default_value[:3])>.3) for n in m.node_tree.nodes) and not SCREEN.search(o.name):
    em[m.name]=em.get(m.name,0)+1
 print('FIXTURES',key,em,flush=True)
print('SCAN complete',flush=True)
