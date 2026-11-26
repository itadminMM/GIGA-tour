"""Darker squares where roads meet (client request, 2 November 2026), applied after frame_fixes.py.

Where one road runs into another, both road slabs had their tops at exactly the same height over the shared area,
so each surface shadowed the other there and the crossing rendered as a darker square. Paved surfaces at the same
height that overlap are now given separate levels 3 mm apart (the bigger surface stays on top), so only one surface
shows in the shared area. The radiused corner pieces at the junctions follow the lower of the roads they join.

Changed regions go to the scene's 'v9_roadfix_regions' for changed_frames.py --key v9_roadfix_regions.
"""
import bpy,json
from mathutils import Vector

s=bpy.context.scene
if s.get('v9_roadfix_fixed'):raise RuntimeError('road_fixes.py has already been applied to this file')
regions=[]
STEP=.003
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
def top_poly(o):
 # The paved top face in plan: the convex hull of the vertices at the object's highest level.
 M=o.matrix_world;pts=[M@v.co for v in o.data.vertices];zt=max(p.z for p in pts)
 ps=sorted({(round(p.x,4),round(p.y,4)) for p in pts if p.z>zt-.001})
 def cross(o_,a,b):return (a[0]-o_[0])*(b[1]-o_[1])-(a[1]-o_[1])*(b[0]-o_[0])
 lo_,hi_=[],[]
 for p in ps:
  while len(lo_)>=2 and cross(lo_[-2],lo_[-1],p)<=0:lo_.pop()
  lo_.append(p)
 for p in reversed(ps):
  while len(hi_)>=2 and cross(hi_[-2],hi_[-1],p)<=0:hi_.pop()
  hi_.append(p)
 return zt,lo_[:-1]+hi_[:-1]
def area(P):return abs(sum(P[i][0]*P[i-1][1]-P[i-1][0]*P[i][1] for i in range(len(P))))/2
def overlap(A,B,tol=.01):
 # Separating-axis test for two convex polygons; touching edges do not count as overlap.
 for P in (A,B):
  for i in range(len(P)):
   ex,ey=P[i][0]-P[i-1][0],P[i][1]-P[i-1][1];nx,ny=-ey,ex;L=(nx*nx+ny*ny)**.5
   if L<1e-9:continue
   pa=[(q[0]*nx+q[1]*ny)/L for q in A];pb=[(q[0]*nx+q[1]*ny)/L for q in B]
   if max(pa)<=min(pb)+tol or max(pb)<=min(pa)+tol:return False
 return True

# Paved slabs (roads, forecourts, courts, paths): not kerbs, markings, joints, bays or the junction corners.
SKIP=('kerb','marking','joint','Parking bay','Dock approach','Radiused road junction','drainage')
slabs=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render or not o.data.vertices:continue
 if not any(c.name in('V7 | Connected roads and walks','V8 | Operational hardscape') for c in o.users_collection):continue
 if any(k.lower() in o.name.lower() for k in SKIP):continue
 zt,P=top_poly(o)
 if len(P)>=3 and area(P)>2:slabs.append((o,zt,P))
# Level each group of slabs that share a top height: biggest first, each on the highest level its overlaps allow.
level={};slabs.sort(key=lambda t:-area(t[2]))
for o,zt,P in slabs:
 used={level[q.name] for q,zq,Q in slabs if q.name in level and abs(zq-zt)<.002 and overlap(P,Q)}
 level[o.name]=min(k for k in range(10) if k not in used)
n=0
for o,zt,P in slabs:
 k=level[o.name]
 if not k:continue
 if o.data.users>1:o.data=o.data.copy()
 M=o.matrix_world;Mi=M.inverted();mark(*bbox(o))
 for v in o.data.vertices:
  w=M@v.co
  if w.z>zt-.001:w.z=zt-STEP*k;v.co=Mi@w
 o.data.update();n+=1
 print('ROADFIX lowered',o.name,'by',round(STEP*k*1000),'mm',flush=True)
# Mark each shared area (where the darker squares were).
for i,(o,zt,P) in enumerate(slabs):
 for q,zq,Q in slabs[i+1:]:
  if abs(zq-zt)<.002 and overlap(P,Q):
   xs=[max(min(p[0] for p in P),min(p[0] for p in Q)),min(max(p[0] for p in P),max(p[0] for p in Q))]
   ys=[max(min(p[1] for p in P),min(p[1] for p in Q)),min(max(p[1] for p in P),max(p[1] for p in Q))]
   mark(Vector((xs[0],ys[0],zt-.01)),Vector((xs[1],ys[1],zt)))
print('ROADFIX slabs lowered',n,flush=True)

# Junction corners: flush with the lower of the roads they join.
cur={o.name:zt-STEP*level[o.name] for o,zt,P in slabs}
n=0
for j in s.objects:
 if not j.name.startswith('V8 | Radiused road junction') or j.type!='MESH':continue
 lo,hi=bbox(j);J=[(lo.x,lo.y),(hi.x,lo.y),(hi.x,hi.y),(lo.x,hi.y)]
 near=[cur[o.name] for o,zt,P in slabs if overlap(J,P,tol=-.05)]
 if not near:continue
 t=min(near);M=j.matrix_world;Mi=M.inverted()
 if j.data.users>1:j.data=j.data.copy()
 zt=max((M@v.co).z for v in j.data.vertices)
 for v in j.data.vertices:
  w=M@v.co
  if w.z>zt-.001:w.z=t;v.co=Mi@w
 j.data.update();mark(*bbox(j));n+=1
print('ROADFIX junction corners levelled',n,flush=True)

s['v9_roadfix_regions']=json.dumps(regions);s['v9_roadfix_fixed']=True
