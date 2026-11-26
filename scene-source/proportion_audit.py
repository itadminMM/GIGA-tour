"""Real-world proportion audit for the campus (evidence for QUALITY-GATE.md).

Measures every rendered object whose name matches a known kind of equipment, furniture or vehicle and compares it
with the real-world range for that kind. Library kits placed as collection instances are measured as placed.
Prints 'OUT <kind> ...' for each object outside its range, then 'AUDIT <kind> checked n out m' and a total.

Usage: blender -b <blend> -P proportion_audit.py
"""
import bpy,re
from collections import defaultdict
from mathutils import Vector

s=bpy.context.scene
for l in s.view_layers:l.use='Complete' in l.name
for o in s.objects:
 if o.hide_render:o.hide_viewport=True
VL=next(l for l in s.view_layers if l.use);dg=VL.depsgraph;dg.update()

# kind: (name pattern, {measure: (min, max)}) in metres. Measures: h (height), w (largest plan size),
# d (smallest plan size), top / bottom (height of the object's top / bottom above the floor beneath it).
RULES={
 'drum 200 L':(r'V9 \| 200 L steel drum',{'h':(.84,.96),'w':(.54,.64)}),
 'IBC tote':(r'V9 \| IBC HDPE bottle',{'h':(.85,1.1),'w':(1.0,1.3)}),
 'warehouse pallet load':(r'Contained material pallet',{'w':(.8,1.3),'d':(.75,1.25),'h':(.6,1.9)}),
 'forklift mast':(r'^Forklift mast',{'h':(2.0,3.4)}),
 # the client's forklift model (real_forklift.py), measured as placed; a lowered 3 m-lift mast stands 2.0-2.2 m
 'forklift lowered mast':(r'V9 \| Forklift mast',{'top':(1.95,2.4)}),
 'forklift overhead guard':(r'V9 \| Forklift overhead guard',{'top':(2.0,2.45)}),
 'forklift body':(r'V9 \| Forklift body',{'w':(1.9,2.7),'d':(.95,1.3)}),
 'forklift drive tyre':(r'V9 \| Forklift tyre front',{'h':(.55,.75)}),
 'forklift forks':(r'V9 \| Forklift fork$',{'w':(.95,1.25)}),
 'office desk':(r'office_manager_desk',{'top':(.70,.80)}),
 'office chair':(r'ikea_markus',{'h':(1.0,1.45)}),
 'desk monitor':(r'monitor_27|Monitor stand',{}),
 'desk phone':(r'YealinkT58Pro',{'w':(.18,.3)}),
 'keyboard':(r'^keyboard$',{'w':(.35,.5)}),
 'coffee cup':(r'^coffee_cup$',{'w':(.07,.13)}),
 'lab bench top':(r'Laboratory work surface',{'top':(.85,.97)}),
 'lab stool':(r'Laboratory stool|V9 \| Lab stool$',{'w':(.3,.62),'top':(.55,.8)}),
 'lab faucet':(r'Laboratory faucet',{'h':(.2,.45)}),
 'lab sink bowl':(r'V9 \| Laboratory sink bowl',{'w':(.5,.85),'h':(.15,.3)}),
 'microscope':(r'V4 \| microscope stand',{'h':(.25,.6)}),
 # the R&D microscopes and fume hoods as rebuilt by realism_fixes.py
 'microscope eyepiece':(r'V9 \| Microscope eyecup',{'top':(1.2,1.45)}),
 'microscope base':(r'V9 \| Microscope base',{'w':(.15,.35)}),
 'fume hood':(r'V9 \| Fume hood side panel',{'h':(1.0,2.0),'top':(2.1,2.8)}),
 'fume hood worktop':(r'V9 \| Fume hood worktop',{'top':(.85,.97)}),
 'fume hood sash':(r'V9 \| Fume hood sash$',{'bottom':(.75,1.35)}),
 'control console worktop':(r'V9 \| Console worktop',{'top':(.70,.80)}),
 # the client's 2 November equipment (client_changes_nov2.py)
 'PC monitor':(r'V9 \| Nov2 .* monitor$',{'w':(.5,.66),'h':(.4,.56)}),
 'PC tower':(r'V9 \| Nov2 .* PC$',{'h':(.35,.5)}),
 'ICP-OES':(r'V9 \| Nov2 QA/QC ICP-OES',{'h':(.85,1.25),'w':(.75,1.0)}),
 'lab refrigerator':(r'V9 \| Nov2 QA/QC sample refrigerator',{'h':(1.75,2.1),'w':(.6,.85)}),
 'argon cylinders':(r'V9 \| Nov2 QA/QC argon cylinders',{'h':(1.45,1.8)}),
 'overhead stirrer':(r'V9 \| Nov2 R&D stir',{'h':(.65,1.0)}),
 'hotplate stirrer':(r'V9 \| Nov2 R&D hot',{'w':(.18,.4)}),
 'moisture analyser':(r'V9 \| Nov2 .*moist',{'w':(.3,.45),'h':(.18,.3)}),
 'pilot reactor rig':(r'V9 \| Nov2 R&D pilot leach reactor',{'h':(2.0,2.6)}),
 'reagent bottle':(r'V4 \| reagent glass',{'w':(.05,.17),'h':(.1,.35)}),
 'balance pan':(r'V6 \| Weighing pan',{'w':(.05,.2)}),
 'chromatography module':(r'V6 \| Chromatography module',{'w':(.3,.6)}),
 'fume enclosure':(r'Fume enclosure',{'h':(2.1,2.8)}),
 'fume sash':(r'Fume sash',{'bottom':(.75,1.15)}),
 'sample cabinet':(r'Sample storage',{'h':(1.8,2.4)}),
 'filter press plate':(r'FP-30\d plate \d+',{'h':(.6,2.6)}),
 'conveyor casing':(r'Enclosed transfer conveyor',{'d':(.5,2.2)}),
 'guard rail':(r'guarded perimeter rail',{'top':(.9,1.2)}),
 'balustrade':(r'atrium glass balustrade|ADMIN \| atrium rail',{'top':(.9,1.3)}),
 'emergency station':(r'^Wall emergency station$',{'h':(.5,1.3)}),
 'operations desk':(r'Operations desk top',{'top':(.70,.80)}),
 'upholstered chair seat':(r'Upholstered seat',{'top':(.38,.55)}),
 'parked car':(r'(?i)sedan|passenger car body',{'w':(3.8,5.3)}),
 'solar panel':(r'(?i)solar (panel|module)',{'w':(1.0,2.4)}),
}
def measure(o,M):
 bb=[M@Vector(c) for c in o.bound_box]
 lo=Vector([min(p[i] for p in bb) for i in range(3)]);hi=Vector([max(p[i] for p in bb) for i in range(3)])
 # Plan sizes along the object's own axes (a rotated object would inflate a world-axis box).
 ax=[(M.col[i].xyz).length for i in range(3)];loc=[max(c[i] for c in o.bound_box)-min(c[i] for c in o.bound_box) for i in range(3)]
 size=[loc[i]*ax[i] for i in range(3)];up=[abs(M.col[i].xyz.normalized().z) for i in range(3)]
 vert=max(range(3),key=lambda i:up[i]);plan=sorted(size[i] for i in range(3) if i!=vert)
 return lo,hi,{'h':hi.z-lo.z,'w':plan[-1],'d':plan[0]}
def floor_below(p):
 # The floor finish under the object or right beside it (a balustrade stands at a slab edge over a void).
 found=[]
 for dx,dy in ((0,0),(.4,0),(-.4,0),(0,.4),(0,-.4)):
  o=Vector((p.x+dx,p.y+dy,p.z+.25))
  for _ in range(8):
   ok,loc,n,i,obj,m=s.ray_cast(dg,o,Vector((0,0,-1)),distance=12)
   if not ok:break
   if n.z>.7 and re.search(r'(?i)floor|carpet|slab|ground|forecourt|paving',obj.original.name):found.append(loc.z);break
   o=loc-Vector((0,0,.003))
 return max(found) if found else None
counts=defaultdict(lambda:[0,0]);outs=[]
seen=set()
for inst in dg.object_instances:
 o=inst.object;name=o.original.name if hasattr(o,'original') else o.name
 # A curve's own box is not its shape; its evaluated geometry comes through as an instance and is measured instead.
 if o.type in('CURVE','FONT') and not inst.is_instance:continue
 base=re.sub(r'\.\d+$','',name)
 for kind,(pat,rng) in RULES.items():
  if not re.search(pat,base):continue
  M=inst.matrix_world.copy();key=(name,tuple(round(v,2) for v in M.translation))
  if key in seen:break
  seen.add(key);lo,hi,m=measure(o,M);c=(lo+hi)/2
  if 'top' in rng or 'bottom' in rng:
   fz=floor_below(Vector((c.x,c.y,lo.z)))
   if fz is not None:m['top']=hi.z-fz;m['bottom']=lo.z-fz
  bad=[f'{k} {m[k]:.2f} (real {a}-{b})' for k,(a,b) in rng.items() if k in m and not a<=m[k]<=b]
  counts[kind][0]+=1
  if bad:counts[kind][1]+=1;outs.append(f'OUT {kind} | {name} at ({c.x:.1f},{c.y:.1f},{c.z:.1f}) | '+'; '.join(bad))
  break
for line in outs:print(line,flush=True)
for kind in RULES:
 n,b=counts[kind];print(f'AUDIT {kind}: checked {n}, out of range {b}',flush=True)
print('AUDIT total out of range',sum(b for n,b in counts.values()),flush=True)
