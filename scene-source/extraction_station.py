"""The leaching station becomes the Extraction Station (client request, 26 November 2026), applied after
junction_seam_fix.py.

The sign in front of the chemical hall's pilot filter-press grid now reads EXTRACTION STATION, with its
"PILOT FILTER PRESSES" line unchanged. The longer name is set a little smaller if it would otherwise run past the
board. The station's collection and objects are renamed to match.

Changed regions go to the scene's 'v9_extract_regions' for changed_frames.py --key v9_extract_regions.
"""
import bpy,json
from mathutils import Vector

s=bpy.context.scene
if s.get('v9_extract_fixed'):raise RuntimeError('extraction_station.py has already been applied to this file')
regions=[]
FIT=2.2    # the board is 2.8 m wide between its edges; keep 0.3 m clear either side of the lettering
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
n=0
for o in s.objects:
 if o.type!='FONT' or o.hide_render or 'LEACHING STATION' not in o.data.body:continue
 mark(*bbox(o))
 o.data.body=o.data.body.replace('LEACHING STATION','EXTRACTION STATION')
 bpy.context.view_layer.update()
 if o.dimensions.x>FIT:o.data.size*=FIT/o.dimensions.x;bpy.context.view_layer.update()
 mark(*bbox(o));n+=1
 print('EXTRACT sign text',repr(o.data.body),'size',round(o.data.size,3),'width',round(o.dimensions.x,2),flush=True)
for c in bpy.data.collections:
 if c.name=='V9 | Leaching station':c.name='V9 | Extraction station'
for o in s.objects:
 if o.name.startswith('V9 | Leaching station'):
  o.name=o.name.replace('Leaching station','Extraction station')
  if o.data and o.data.name.startswith('V9 | Leaching station'):o.data.name=o.data.name.replace('Leaching station','Extraction station')
print('EXTRACT signs renamed',n,flush=True)

s['v9_extract_regions']=json.dumps(regions);s['v9_extract_fixed']=True
