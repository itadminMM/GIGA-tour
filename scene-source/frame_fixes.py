"""Fixes for defects the client found in the rendered journeys (2 November 2026), applied after leaching_station.py.

A. QA/QC: a 1.3 m process-display screen (with its bezel and trend cursor) hung in mid-room, 1 m above the floor
   with nothing under it, in front of the ICP-OES station. It is hidden, like the free-standing R&D screens before it.
B. Roads: the 27 radiused corner pieces at the road junctions were flat sheets 2 cm above the road with no sides, so
   the dark space under them showed as a black line along the road edge. Each is now a solid piece flush with the
   road top, with sides down to the ground.

Changed regions go to the scene's 'v9_framefix_regions' for changed_frames.py --key v9_framefix_regions.
"""
import bpy,bmesh,json
from mathutils import Vector

s=bpy.context.scene
if s.get('v9_framefix_fixed'):raise RuntimeError('frame_fixes.py has already been applied to this file')
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])

# A. The free-standing QA/QC display: the screen parts whose bottom edge stands clear of everything beneath it.
s.frame_set(1)
for l in s.view_layers:l.use='Complete' in l.name
# Ray casts must ignore what the render does not show; the viewport state is put back afterwards.
was={o.name:o.hide_viewport for o in s.objects}
for o in s.objects:
 if o.hide_render:o.hide_viewport=True
VL=next(l for l in s.view_layers if l.use);dg=VL.depsgraph;dg.update()
n=0
for o in list(s.objects):
 if o.hide_render or not o.name.startswith(('LCD bezel','LCD luminous','V6 | readable process','V6 | live trend cursor')):continue
 lo,hi=bbox(o);c=(lo+hi)/2
 if not(90<c.x<112 and -48<c.y<-10):continue     # the QA/QC lab
 ok,loc,nrm,i,hit,m=s.ray_cast(dg,Vector((c.x,c.y,lo.z-.002)),Vector((0,0,-1)),distance=5)
 if ok and lo.z-loc.z<.3 and 'floor' not in hit.original.name.lower():continue   # it stands on something
 mark(lo,hi);o.hide_render=True;was[o.name]=True;n+=1
for o in s.objects:o.hide_viewport=was.get(o.name,o.hide_viewport)
print('FRAMEFIX QA/QC floating display parts hidden',n,flush=True)

# B. Radiused road junctions: flush with the road top (0.16), with sides down to the ground (0).
TOP,GROUND=.16,0.
done=set();n=0
for o in s.objects:
 if not o.name.startswith('V8 | Radiused road junction') or o.type!='MESH':continue
 M=o.matrix_world
 assert abs(M.col[2].z-1)<1e-6,o.name     # no tilt or vertical scale: local z is world z less the origin height
 mark(*bbox(o))
 if o.data.name in done:n+=1;continue
 done.add(o.data.name);dz=M.translation.z
 bm=bmesh.new();bm.from_mesh(o.data)
 for v in bm.verts:v.co.z=TOP-dz
 rim=[e for e in bm.edges if e.is_boundary]
 new=bmesh.ops.extrude_edge_only(bm,edges=rim)['geom']
 for v in new:
  if isinstance(v,bmesh.types.BMVert):v.co.z=GROUND-dz
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
 bm.to_mesh(o.data);bm.free();o.data.update();n+=1
 mark(*bbox(o))
print('FRAMEFIX road junction pieces closed',n,flush=True)

s['v9_framefix_regions']=json.dumps(regions);s['v9_framefix_fixed']=True
