"""Defects found by defect_scan.py after strict_review_fixes_2.py, applied after it.

L. Operations control room: the monitors' small trend cursors are animated across their screens, so moving the monitors
   onto the new consoles left the cursors at the old desk positions, floating in mid-air. They are removed (the trend
   charts on the screens stay).
M. Laboratory benches: the instruments stood 3-6 cm into the worktops (the worktops were raised after the instruments
   were placed) and the copies on the QA/QC bench ends sank 5 cm into the bench tops. Each instrument, found as a
   cluster of touching parts, is lifted (or lowered) to stand on the surface under it.

Changed regions go to the scene's 'v9_strict3_regions' for changed_frames.py --key v9_strict3_regions.
"""
import bpy,json,re
from mathutils import Vector,Matrix

s=bpy.context.scene
if s.get('v9_strict3_fixed'):raise RuntimeError('strict_review_fixes_3.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
def fcurves_of(o):
 ad=o.animation_data
 if not ad or not ad.action:return []
 out=[]
 for L in getattr(ad.action,'layers',[]):
  for st in L.strips:
   cb=st.channelbag(ad.action_slot) if ad.action_slot else None
   if cb:out+=list(cb.fcurves)
 return out or list(getattr(ad.action,'fcurves',[]))
shifted=set()
def move(o,M):
 # Animated location keys move with the object (once per shared action), so the next frame change keeps the move.
 mark(*bbox(o));before=o.location.copy();o.matrix_world=M@o.matrix_world;d=o.location-before
 for fc in fcurves_of(o):
  key=(fc.id_data.name if fc.id_data else '',fc.data_path,fc.array_index)
  if fc.data_path=='location' and key not in shifted:
   shifted.add(key)
   for kp in fc.keyframe_points:
    for v in (kp.co,kp.handle_left,kp.handle_right):v[1]+=d[fc.array_index]
 mark(*bbox(o))

# L. Trend cursors stranded in the control room.
n=0
for o in s.objects:
 if o.name.startswith('V6 | live trend cursor') and not o.hide_render:
  p=o.matrix_world.translation;lo,hi=bbox(o)
  if -8<lo.x<27 and -176<lo.y<-134 and 7<lo.z<9:mark(lo,hi);o.hide_render=True;o.hide_viewport=True;n+=1
print('STRICT3 control room trend cursors removed',n,flush=True)

# M. Instruments onto their bench surfaces.
LABS=((68,152,-116,-74),(90.5,129.5,-46,-4))
def in_labs(p):return any(x0<p.x<x1 and y0<p.y<y1 for x0,x1,y0,y1 in LABS)
surfaces=[(o,)+bbox(o) for o in s.objects if o.name.startswith(('Laboratory work surface','Laboratory bench')) and not o.hide_render and o.type=='MESH' and in_labs((bbox(o)[0]+bbox(o)[1])/2)]
SKIP=('Laboratory','Inset sink','V9 | Laboratory sink','Cabinet handle','Lab cabinet drawer pull','V9 | Lab stool','V9 | Knee space','V6 | Instrument power lead','Stool leg')
def surface_under(c,z):
 # the highest bench surface whose footprint holds c and whose top is no more than 12 cm above z
 tops=[hi.z for o,lo,hi in surfaces if lo.x-.02<c.x<hi.x+.02 and lo.y-.02<c.y<hi.y+.02 and hi.z<=z+.12]
 return max(tops) if tops else None
items=[]
for o in s.objects:
 if o.hide_render or o.type not in('MESH','CURVE','FONT') or o.name.startswith(SKIP):continue
 lo,hi=bbox(o);c=(lo+hi)/2
 if not in_labs(c):continue
 t=surface_under(c,lo.z)
 if t is not None and t-.12<lo.z<t+.6:items.append((o,lo,hi))
# Clusters of parts that touch (boxes within 1.5 cm of each other).
parent=list(range(len(items)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
order=sorted(range(len(items)),key=lambda i:items[i][1].x)
for a_i,a in enumerate(order):
 _,alo,ahi=items[a]
 for b in order[a_i+1:]:
  _,blo,bhi=items[b]
  if blo.x>ahi.x+.015:break
  if all(blo[k]<ahi[k]+.015 and bhi[k]>alo[k]-.015 for k in (1,2)):parent[find(a)]=find(b)
clusters={}
for i in range(len(items)):clusters.setdefault(find(i),[]).append(items[i])
moved=anim=0
for parts in clusters.values():
 lo=min(p[1].z for p in parts);low=min(parts,key=lambda p:p[1].z);c=(low[1]+low[2])/2
 t=surface_under(c,lo)
 if t is None:continue
 dz=t-lo
 if .003<abs(dz)<.1:
  for o,_,_ in parts:
   anim+=bool(fcurves_of(o));move(o,Matrix.Translation((0,0,dz)))
  moved+=1
print('STRICT3 bench instruments set on their surfaces',moved,'of',len(clusters),'clusters; animated parts',anim,flush=True)

s['v9_strict3_regions']=json.dumps(regions);s['v9_strict3_fixed']=True
