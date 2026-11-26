"""Faint seam at the road-junction corners (client request, 3 November 2026), applied after real_forklift.py.

After frame_fixes.py and road_fixes.py each radiused corner piece sat flush with the road it joins, edge to edge.
Rays slipping through the hairline crack between the two separate pieces reached the unlit side of the road slab, so
a faint dark seam still showed along the joins. Each corner piece now lies 1 mm above the lower of the roads it
joins and runs 3 cm onto both roads, so the join is an overlap rather than a crack. Under the higher road the overlap
is hidden; on the lower road the 1 mm step cannot be seen.

Changed regions go to the scene's 'v9_seamfix_regions' for changed_frames.py --key v9_seamfix_regions.
"""
import bpy,json
from mathutils import Vector

s=bpy.context.scene
if s.get('v9_seamfix_fixed'):raise RuntimeError('junction_seam_fix.py has already been applied to this file')
LIFT,REACH=.001,.03
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
n=0
for j in s.objects:
 if not j.name.startswith('V8 | Radiused road junction') or j.type!='MESH':continue
 M=j.matrix_world;Mi=M.inverted()
 if j.data.users>1:j.data=j.data.copy()
 W=[M@v.co for v in j.data.vertices];zt=max(w.z for w in W)
 top=[i for i,w in enumerate(W) if w.z>zt-.001];c=sum((W[i] for i in top),Vector())/len(top)
 # The two straight sides of the top face are its long edges (the arc is cut into short segments).
 face=max((p for p in j.data.polygons if all(i in top for i in p.vertices)),key=lambda p:len(p.vertices))
 vs=list(face.vertices);sides=[]
 for a,b in zip(vs,vs[1:]+vs[:1]):
  e=W[b]-W[a];e.z=0
  if e.length>1.0:
   nrm=Vector((e.y,-e.x,0)).normalized()
   mid=(W[a]+W[b])/2
   if nrm.dot(mid-c)<0:nrm=-nrm
   sides.append((W[a].xy.copy(),W[b].xy.copy(),nrm))
 assert len(sides)==2,(j.name,len(sides))
 def on(p,a,b):
  ab=b-a;t=(p-a).dot(ab)/ab.length_squared;return -1e-4<=t<=1+1e-4 and (a+ab*t-p).length<1e-3
 for v,w in zip(j.data.vertices,W):
  d=Vector((0,0,0))
  for a,b,nrm in sides:
   if on(w.xy,a,b):d+=nrm*REACH
  w=w+d
  if w.z>zt-.001:w.z=zt+LIFT
  v.co=Mi@w
 j.data.update();mark(*bbox(j));n+=1
print('SEAMFIX junction corners overlapped onto their roads',n,flush=True)

s['v9_seamfix_regions']=json.dumps(regions);s['v9_seamfix_fixed']=True
