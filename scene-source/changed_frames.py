"""List the journey frames that show anything scale_fixes.py or signage_fixes.py changed, so only those are re-rendered.

Usage: blender -b <blend> -P changed_frames.py -- <destination> [<destination> ...]
Prints 'CHANGED <destination> <first>-<last> ...' (frame ranges) from the regions stored in the scene's
'v9_scale_regions'. A region counts as shown in a frame when a point just outside its box lies inside the camera
view and nothing that renders stands between the camera and that point. The camera comes from the journey path
itself, so the scene is never stepped through its frames.
"""
import bpy,sys,json,math
import numpy as np
from pathlib import Path
from mathutils import Vector
here=Path(__file__).resolve().parent
dests=sys.argv[sys.argv.index('--')+1:];key='v9_scale_regions'
if '--key' in dests:i=dests.index('--key');key=dests[i+1];del dests[i:i+2]
s=bpy.context.scene
for l in s.view_layers:l.use='Complete' in l.name
g={'bpy':bpy,'__file__':str(here/'journey.py')};sys.argv=[sys.argv[0],'--','--dest',dests[0]]
exec((here/'journey.py').read_text(),g)
# Ray casts must ignore what the render does not show (archived placeholders are hidden only from the render).
for o in s.objects:
 if o.hide_render:o.hide_viewport=True
VL=next(l for l in s.view_layers if l.use);dg=VL.depsgraph;dg.update()
regions=np.array(json.loads(s[key]))
BOX=g['BUILDINGS']
def inside(c,b):(x0,x1),(y0,y1),_=b;return x0<c[0]<x1 and y0<c[1]<y1
def points(d):
 # This building's interior changes and every exterior change (signs); other buildings' interiors cannot be seen.
 own=g['DESTINATIONS'][d]['box'];cells={}
 for r in regions:
  c=(r[:3]+r[3:])/2
  if not inside(c,own) and any(inside(c,(b[0],b[1],None)) for b in BOX):continue
  k=tuple((c[:2]//2).astype(int))+(int(c[2]//2),)
  lo,hi=cells.get(k,(r[:3],r[3:]));cells[k]=(np.minimum(lo,r[:3]),np.maximum(hi,r[3:]))
 pts=[]
 for lo,hi in cells.values():
  lo,hi=lo-.05,hi+.05;c=(lo+hi)/2
  pts+=[(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
  pts+=[(lo[0],c[1],c[2]),(hi[0],c[1],c[2]),(c[0],lo[1],c[2]),(c[0],hi[1],c[2]),(c[0],c[1],lo[2]),(c[0],c[1],hi[2])]
 return np.array(pts)
for d in dests:
 P=points(d)
 frames=g['build_path'](g['DESTINATIONS'][d]);shown=[]
 for f,(pos,tgt,lens,exp,u) in enumerate(frames):
  R=np.array((tgt-pos).to_track_quat('-Z','Y').to_matrix());eye=np.array(pos)
  local=(P-eye)@R;depth=-local[:,2]
  ok=depth>.05
  x=np.where(ok,local[:,0]/np.maximum(depth,1e-6)*lens/18,9);y=np.where(ok,local[:,1]/np.maximum(depth,1e-6)*lens/10.125,9)
  view=np.nonzero(ok&(np.abs(x)<=1.02)&(np.abs(y)<=1.02)&(depth<220))[0]
  # Nearest points first: a visible change is usually close to the camera.
  view=view[np.argsort(depth[view])]
  e=Vector(pos)
  for i in view:
   p=Vector(P[i]);dv=p-e;dist=dv.length
   hit,loc,n,idx,o,m=s.ray_cast(dg,e,dv/dist,distance=dist)
   if not hit or (loc-e).length>dist-.02:shown.append(f);break
 ranges=[];start=prev=None
 for f in shown:
  if start is None:start=prev=f
  elif f==prev+1:prev=f
  else:ranges.append((start,prev));start=prev=f
 if start is not None:ranges.append((start,prev))
 print('CHANGED',d,' '.join(f'{a}-{b}' for a,b in ranges) or 'none',flush=True)
