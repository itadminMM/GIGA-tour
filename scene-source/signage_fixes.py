"""Building name signs (client review, 28 October), applied after scale_fixes.py.

Every building showed two names: an ivory nameplate on a blue panel (the old reference signage) and a blue-on-white
fascia sign. Each building keeps one, the fascia sign. The six tour buildings' signs read exactly as the site menu
names them (R&D, QA / QC, Operations & People, Mechanical Processing, Chemical Processing, Warehousing); the new
lettering is cut from the existing fascia signs so the typeface and colour match.
"""
import bpy,json
import numpy as np
from mathutils import Vector

s=bpy.context.scene
# Runs once: a second run would cut letters from signs that were already recomposed.
if s.get('v9_signage_fixed'):raise RuntimeError('signage_fixes.py has already been applied to this file')
regions=json.loads(s.get('v9_scale_regions','[]'))
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mark(o):lo,hi=bbox(o);regions.append([round(v,3) for v in (*lo,*hi)])

# 1. The second names: ivory lettering on blue panels.
gone=0
for o in list(bpy.data.collections['V3 | Site | reference signage'].all_objects):
 if o is not None and not o.hide_render:mark(o);o.hide_render=True;o.hide_viewport=True;gone+=1
print('SIGNS nameplates removed',gone,flush=True)

# 2. Fascia signs that do not read as the menu name are recomposed from letters of the existing signs.
def load(name):
 im=bpy.data.images[name];w,h=im.size;a=np.empty(w*h*4,np.float32);im.pixels.foreach_get(a);return im,a.reshape(h,w,4)
def tokens(a):
 # Column runs of lettering grouped into words; returns words as lists of glyph runs (start, end).
 bg=a[0,0];ink=(np.abs(a[:,:,:3]-bg[:3]).max(axis=2)>.08).any(axis=0)
 runs=[];start=None
 for x,v in enumerate(ink):
  if v and start is None:start=x
  if not v and start is not None:runs.append((start,x));start=None
 if start is not None:runs.append((start,len(ink)))
 words=[[runs[0]]]
 for prev,r in zip(runs,runs[1:]):
  if r[0]-prev[1]>a.shape[0]*.18:words.append([r])
  else:words[-1].append(r)
 return words
def crop(a,word,glyph=None):
 runs=word if glyph is None else [word[glyph]];return a[:,runs[0][0]:runs[-1][1]]
def letter_gap(a):w=max(tokens(a),key=len);return int(np.median([b[0]-p[1] for p,b in zip(w,w[1:])]))
def word_gap(a):w=tokens(a);return w[1][0][0]-w[0][-1][1]
def compose(target,pieces,gaps):
 im,a=load(target);out=np.empty_like(a);out[:]=a[0,0]
 x=(a.shape[1]-sum(p.shape[1] for p in pieces)-sum(gaps))//2
 for p,g in zip(pieces,gaps+[0]):out[:,x:x+p.shape[1]]=p;x+=p.shape[1]+g
 im.pixels.foreach_set(out.ravel());im.update();im.pack()
signs={o.material_slots[0].material.name:o for o in s.objects if o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name.startswith('sign_')}
_,research=load('Image_2');_,mech=load('Image_8');_,chem=load('Image_10');_,ware=load('Image_7')
rw,mw,cw,ww=tokens(research),tokens(mech),tokens(chem),tokens(ware)
# RESEARCH & DEVELOPMENT, MECHANICAL PROCESSING, HHM / CHEMICAL REFINING, WAREHOUSING & LOGISTICS
assert [len(rw),len(mw),len(cw),len(ww)]==[3,2,4,3],('unexpected sign words',len(rw),len(mw),len(cw),len(ww))
g=letter_gap(research)
compose('Image_2',[crop(research,rw[0],0),crop(research,rw[1]),crop(research,rw[2],0)],[g,g])            # R & D
compose('Image_10',[crop(chem,cw[2]),crop(mech,mw[1])],[word_gap(mech)])                                  # CHEMICAL PROCESSING
compose('Image_7',[crop(ware,ww[0])],[])                                                                   # WAREHOUSING
for m in ('sign_2','sign_10','sign_7'):mark(signs[m])
print('SIGNS fascia recomposed: R&D, CHEMICAL PROCESSING, WAREHOUSING',flush=True)

# 3. Operations & People: the canopy lettering names the building instead of the company, in the fascia blue.
canopy=bpy.data.objects['GIGA MINES.002'];mark(canopy)
blue=bpy.data.materials.get('V9 sign blue') or bpy.data.materials.new('V9 sign blue');blue.use_nodes=True
p=blue.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.018,.165,.343,1);p.inputs['Roughness'].default_value=.35
canopy.data.body='OPERATIONS & PEOPLE';canopy.data.extrude=.012;canopy.data.materials.clear();canopy.data.materials.append(blue)
bpy.context.view_layer.update();mark(canopy)
print('SIGNS canopy now reads OPERATIONS & PEOPLE',flush=True)

s['v9_scale_regions']=json.dumps(regions);s['v9_signage_fixed']=True
