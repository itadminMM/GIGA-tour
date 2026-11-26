"""Proportion fixes from the client's second detail review (28 October), applied after detail_fixes.py.

Each block below was built at a size that did not match the real equipment beside it. It is resized about the point
where it meets the floor or bench, so nothing ends up floating or sunk, and only these blocks change.

- Chemical hall: the two filter presses (FP-301, FP-302) were built at about 1.8x (3.8 m plates, 4.45 m tall) and
  dwarfed the 200 L drums beside them; they become a standard 2 m-plate press. The guard rail keeps its human height
  and is shortened to the new press, the slurry feed turns down into a floor sleeve instead of ending in mid-air, and
  the press HMI and beacon stand on a post on the power pack instead of hanging above it.
- Chemical hall: the walkway marking was a single 12 cm stripe in 15 m pieces that read as a pipe lying on the floor;
  it becomes a continuous painted walkway with two edge lines.
- R&D and QA/QC: stools (64 cm seats), microscopes (1 m tall), reagent bottles (28 cm wide), balances (32 cm pans),
  chromatography stacks, the R&D bench display (3.3 m), fume enclosures (4 m tall, sash opening from 1.7 m) and the
  QA sample cabinets (3.2 m tall, blank) are brought to real sizes.
- Operations control room: the office furniture kit was instanced at 1.35x (1 m desks, 1.77 m chairs, 30 x 42 cm
  A4 sheets); it returns to 1.0 and the desk monitors move down onto the lower desks at 27-inch size.
- Mechanical hall: the transfer conveyors narrow from a 4.2 m casing to 1.8 m.
- Warehouse: each 2.8 x 2.7 m rack load becomes four standard 1.0 x 1.2 m pallets, and each 10 m rack run gets
  front and back upright frames at 3.3 m bays.

Every changed region is stored in the scene ('v9_scale_regions') so only frames that show a change are re-rendered.
"""
import bpy,math,re,random,bmesh,json
from mathutils import Vector,Matrix

s=bpy.context.scene
# Runs once on a file that has not had it: a second run would shrink everything again.
if bpy.data.collections.get('V9 | Scale fittings'):raise RuntimeError('scale_fixes.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
VL=next(l for l in s.view_layers if l.use)
fit=bpy.data.collections.new('V9 | Scale fittings');s.collection.children.link(fit)
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def centre(o):lo,hi=bbox(o);return (lo+hi)/2
def union(objs):
 bs=[bbox(o) for o in objs];return Vector([min(b[0][i] for b in bs) for i in range(3)]),Vector([max(b[1][i] for b in bs) for i in range(3)])
def depsgraph():d=VL.depsgraph;d.update();return d
def scaling(pivot,k):
 kx,ky,kz=(k,k,k) if isinstance(k,(int,float)) else k
 return Matrix.Translation(pivot)@Matrix.Diagonal((kx,ky,kz,1))@Matrix.Translation(-pivot)
regions=[]
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
def hide(o):mark(*bbox(o));o.hide_render=True;o.hide_viewport=True
def fcurves(o):
 ad=o.animation_data
 if not ad or not ad.action:return []
 try:
  from bpy_extras.anim_utils import action_get_channelbag_for_slot
  cb=action_get_channelbag_for_slot(ad.action,ad.action_slot);return list(cb.fcurves) if cb else []
 except ImportError:return list(ad.action.fcurves)
def xform(o,T):
 # Apply a world-space transform; keyframed locations (the live trend cursors) are transformed with it.
 lo,hi=bbox(o)
 A=o.matrix_world@o.matrix_basis.inverted();M=A.inverted()@T@A
 curves={fc.array_index:fc for fc in fcurves(o) if fc.data_path=='location'}
 static=o.location.copy()
 old={i:[(k.co.x,k.co.y,k.handle_left.y,k.handle_right.y) for k in fc.keyframe_points] for i,fc in curves.items()}
 def loc_at(f):return Vector([curves[j].evaluate(f) if j in curves else static[j] for j in range(3)])
 full={i:[loc_at(f) for f,_,_,_ in old[i]] for i in curves}
 o.matrix_world=T@o.matrix_world
 for i,fc in curves.items():
  for k,(f,v,hl,hr),L in zip(fc.keyframe_points,old[i],full[i]):
   nv=(M@L)[i];k.co.y=nv;k.handle_left.y=nv+(hl-v)*M[i][i];k.handle_right.y=nv+(hr-v)*M[i][i]
  fc.update()
 nlo,nhi=bbox(o);mark(Vector([min(lo[i],nlo[i]) for i in range(3)]),Vector([max(hi[i],nhi[i]) for i in range(3)]))
def mat(name,rgb,metal=0,rough=.5):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF']
 p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
steel=mat('V9 galvanised steel',(.5,.52,.53),.8,.42)
seam=mat('V9 cabinet door seam',(.04,.045,.05),0,.6)
def box(name,c,d,m):
 me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);fit.objects.link(o);o.location=c;o.scale=d;me.materials.append(m)
 c,d=Vector(c),Vector(d);mark(c-d/2,c+d/2);return o
def disc(name,c,r,depth,m):
 me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=32,radius1=r,radius2=r,depth=depth);bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);fit.objects.link(o);o.location=c;me.materials.append(m)
 c=Vector(c);mark(c-Vector((r,r,depth/2)),c+Vector((r,r,depth/2)));return o
def copy_of(src):
 o=src.copy()
 for col in src.users_collection:
  if o.name not in col.objects:col.objects.link(o)
 return o
def floor_at(x,y,z,named=False):
 # Archived placeholders are hidden from the render but not from ray casts: look through them. With named=True,
 # also look through furniture to the floor finish itself.
 dg=depsgraph();o=Vector((x,y,z))
 for _ in range(12):
  ok,loc,n,i,obj,m=s.ray_cast(dg,o,Vector((0,0,-1)),distance=5)
  if not ok:return None
  if not obj.original.hide_render and (not named or re.search(r'(?i)floor|carpet|slab',obj.original.name)):return loc.z
  o=loc-Vector((0,0,.001))
def inside(c,box):(x0,x1),(y0,y1)=box;return x0<c.x<x1 and y0<c.y<y1
RND=((68,152),(-116,-74));QA=((90.5,129.5),(-46,-4))

# 1. Filter presses: a standard 2 m-plate press, scaled about the fixed-head end of its front foot line.
for tag in ('FP-301','FP-302'):
 foot=bpy.data.objects[f'{tag} foot'];flo,fhi=bbox(foot);P=Vector(((flo.x+fhi.x)/2,flo.y,flo.z))
 pack=bpy.data.objects[f'{tag} hydraulic power pack'];plo,phi=bbox(pack)
 def above_pack(o):
  lo,hi=bbox(o);return plo.x-.3<lo.x and hi.x<phi.x+.3 and plo.y-.3<lo.y and hi.y<phi.y+.3 and lo.z>phi.z-.1 and hi.z<phi.z+3
 guard=[o for o in s.objects if o.name.startswith(f'{tag} guarded perimeter')]
 hmi=[o for o in s.objects if o.type in('MESH','CURVE','FONT') and not o.name.startswith('FP-') and not o.hide_render and above_pack(o)]
 parts=[o for o in s.objects if o.name.startswith(tag) and o not in guard]
 for o in parts+hmi:xform(o,scaling(P,.55))
 # The HMI stands on a post from the power pack; the beacon sits on top of the screen.
 plo,phi=bbox(pack);bez=next(o for o in hmi if o.name.startswith('LCD bezel'));blo,bhi=bbox(bez);mid=(blo.z+bhi.z)/2
 box(f'V9 | {tag} HMI post',((blo.x+bhi.x)/2,bhi.y+.05,(phi.z+mid)/2),(.08,.08,mid-phi.z),steel)
 box(f'V9 | {tag} HMI mounting plate',((blo.x+bhi.x)/2,bhi.y+.015,mid),(.22,.02,.16),steel)
 beacon=[bpy.data.objects[f'{tag} beacon base'],bpy.data.objects[f'{tag} amber beacon']];rlo,rhi=bbox(beacon[0])
 for o in beacon:xform(o,Matrix.Translation(Vector((bhi.x-.12-(rlo.x+rhi.x)/2,(blo.y+bhi.y)/2-(rlo.y+rhi.y)/2,bhi.z-rlo.z))))
 # Guard rail: same height, shortened to the new press length.
 lo_all,hi_all=union(parts)
 rail=next(o for o in guard if 'rail' in o.name);posts=sorted([o for o in guard if 'post' in o.name],key=lambda o:centre(o).x)
 rlo,rhi=bbox(rail);end=hi_all.x+.05
 xform(rail,scaling(Vector((rlo.x,0,0)),((end-rlo.x)/(rhi.x-rlo.x),1,1)))
 xform(posts[-1],Matrix.Translation(Vector((end-centre(posts[-1]).x,0,0))))
 # Slurry feed: the free end turns down into a floor sleeve.
 pipe=bpy.data.objects[f'{tag} slurry feed'];sp=pipe.data.splines[0];W=pipe.matrix_world;Wi=W.inverted()
 pts=[W@p.co.xyz for p in sp.points];first_end=pts[0].y<pts[-1].y
 e,prev=(pts[0],pts[1]) if first_end else (pts[-1],pts[-2])
 d=Vector((e.x-prev.x,e.y-prev.y,0)).normalized();fz=floor_at(e.x+d.x*.25,e.y+d.y*.25,e.z) or flo.z
 tail=[e+d*.09+Vector((0,0,-.02)),e+d*.16+Vector((0,0,-.08)),e+d*.2+Vector((0,0,-.18))]
 tail.append(Vector((tail[-1].x,tail[-1].y,fz-.05)))
 co=[p.co.copy() for p in sp.points];new=[(Wi@t).to_4d() for t in tail]
 seq=(list(reversed(new))+co) if first_end else (co+new)
 sp.points.add(len(new))
 for p,v in zip(sp.points,seq):p.co=v
 mark(*bbox(pipe))
 disc(f'V9 | {tag} slurry floor sleeve',(tail[-1].x,tail[-1].y,fz+.015),pipe.data.bevel_depth*pipe.matrix_world.to_scale().x+.07,.03,steel)
 print('SCALE press',tag,'parts',len(parts),'hmi',len(hmi),'length',round(hi_all.x-lo_all.x,2),'height',round(hi_all.z-flo.z,2),flush=True)

# 2. Chemical walkway: two continuous edge lines instead of one 12 cm stripe in pieces.
lines=sorted([o for o in s.objects if o.name.startswith('Chemical pedestrian line') and not o.hide_render],key=lambda o:centre(o).y)
if lines:
 paint=lines[0].active_material;y0=bbox(lines[0])[0].y;y1=bbox(lines[-1])[1].y;x=centre(lines[0]).x
 fz=floor_at(x,(y0+y1)/2,3) or 1.0
 blocked=[]
 for o in s.objects:
  n=o.name.lower()
  if o.hide_render or o.type not in('MESH','CURVE') or o in lines or any(k in n for k in ('floor','grime','decal','line','stain')):continue
  lo,hi=bbox(o)
  if lo.x<x+.12 and hi.x>x-1.55 and lo.z<fz+.1 and hi.z>fz+.005 and hi.y>y0 and lo.y<y1 and max(hi-lo)<40:blocked.append((lo.y-.3,hi.y+.3,o.name))
 runs=[[y0,y1]]
 for a,b,n in sorted(blocked):
  runs=[r for q in runs for r in ([[q[0],min(q[1],a)],[max(q[0],b),q[1]]] if a<q[1] and b>q[0] else [q]) if r[1]-r[0]>.5]
 for o in lines:hide(o)
 for lx in (x,x-1.4):
  for a,b in runs:box('V9 | Chemical walkway edge line',(lx,(a+b)/2,fz+.002),(.1,b-a,.004),paint)
 print('SCALE walkway runs',[(round(a,1),round(b,1)) for a,b in runs],'blocked by',sorted({n for a,b,n in blocked}),flush=True)

# 3. Laboratory furniture and bench instruments (R&D and QA/QC).
labs=[o for o in s.objects if not o.hide_render and (inside(centre(o),RND) or inside(centre(o),QA))]
leads=[o for o in labs if o.name.startswith('V6 | Instrument power lead')]
hosts=[o for o in labs if o.name.startswith(('V6 | Analytical balance base','V6 | Spectrometer enclosure','V6 | Chromatography module'))]
def host_of(o):c=centre(o);return min(hosts,key=lambda h:(centre(h).xy-c.xy).length)
def bench_pivot(lo,hi):
 # Bottom of the instrument at the point nearest its power lead, so the lead stays plugged in.
 c=(lo+hi)/2;near=[l for l in leads if (centre(l).xy-c.xy).length<.8]
 if not near:return Vector((c.x,c.y,lo.z))
 lc=centre(min(near,key=lambda l:(centre(l).xy-c.xy).length))
 return Vector((min(max(lc.x,lo.x),hi.x),min(max(lc.y,lo.y),hi.y),lo.z))
done=set()
def group_scale(anchors,family,radius,k,label):
 n=0
 for a in anchors:
  c=centre(a)
  grp=[a]+[o for o in labs if o is not a and o.name not in done and family(o,a) and (centre(o).xy-c.xy).length<radius]
  lo,hi=union([o for o in grp if o.type=='MESH'])
  T=scaling(bench_pivot(lo,hi),k)
  for o in grp:xform(o,T);done.add(o.name)
  n+=1
 print('SCALE',label,n,'groups',flush=True)
FL={'rnd':floor_at(124,-96,2.65),'qa':floor_at(116,-39,2.65)}
stools=[o for o in labs if o.name.startswith('Laboratory stool')]
for st in stools:
 c=centre(st);xform(st,scaling(c,(.6,.6,1)))
 fz=FL['rnd'] if inside(c,RND) else FL['qa']
 disc('V9 | Lab stool base',(c.x,c.y,fz+.012),.2,.024,steel)
print('SCALE lab stools',len(stools),'floors',FL,flush=True)
# Gooseneck faucets: 0.52 m tall becomes 0.39 m, scaled about the foot of the spout.
def faucet_foot(o):
 sp=o.data.splines[0];pts=[o.matrix_world@(p.co.xyz if sp.type!='BEZIER' else p.co) for p in (sp.points if sp.type!='BEZIER' else sp.bezier_points)]
 return min(pts,key=lambda p:p.z)
faucets=[o for o in labs if o.name.startswith('Laboratory faucet') and o.type=='CURVE']
for o in faucets:xform(o,scaling(faucet_foot(o),.75))
print('SCALE faucets',len(faucets),flush=True)
group_scale([o for o in labs if o.name.startswith('V4 | microscope base')],lambda o,a:o.name.startswith('V4 | microscope'),.6,.45,'microscopes')
group_scale([o for o in labs if o.name.startswith('V4 | reagent glass')],lambda o,a:o.name.startswith('V4 | reagent cap'),.12,.5,'reagent bottles')
# Displays, lamps, vents, feet and controls belong to whichever instrument they are mounted on.
MOUNTED=('V6 | Instrument display','V6 | Instrument isolation foot','V6 | Instrument ventilation slot','V6 | Module status lamp','V6 | Instrument control','V6 | Lid hinge')
def balance(o,a):
 if o.name.startswith(('V6 | Weighing pan','V6 | Balance','V6 | Sample beaker','V6 | Shield corner')):return True
 return o.name.startswith(MOUNTED) and host_of(o) is a
group_scale([o for o in labs if o.name.startswith('V6 | Analytical balance base')],balance,.45,.5,'balances')
stacks=[]
for m in sorted([o for o in labs if o.name.startswith('V6 | Chromatography module')],key=lambda o:bbox(o)[0].z):
 if not any((centre(m).xy-centre(b).xy).length<.15 for b in stacks):stacks.append(m)
def chrom(o,a):
 if o.name.startswith(('V6 | Module reveal','V6 | Solvent reservoir','V6 | Reservoir cap','V6 | Solvent capillary')):return True
 if o.name.startswith('V6 | Chromatography module'):return (centre(o).xy-centre(a).xy).length<.15
 return o.name.startswith(MOUNTED) and (centre(host_of(o)).xy-centre(a).xy).length<.15
group_scale(stacks,chrom,.5,.65,'chromatography stacks')
# R&D bench display: a 1.65 m screen on its two posts instead of 3.3 m.
sup=[o for o in labs if o.name.startswith('Lab display support')]
if sup:
 slo,shi=union(sup);P=Vector(((slo.x+shi.x)/2,(slo.y+shi.y)/2,slo.z))
 grp=set(sup)
 bez=min((o for o in labs if o.name.startswith('LCD bezel')),key=lambda o:(centre(o).xy-P.xy).length);blo,bhi=bbox(bez)
 for o in labs:
  c=centre(o)
  if blo.x-.05<c.x<bhi.x+.05 and blo.y-.1<c.y<bhi.y+.1 and blo.z-.05<c.z<bhi.z+.05:grp.add(o)
 for o in grp:xform(o,scaling(P,.5))
 print('SCALE R&D bench display',sorted(o.name for o in grp),flush=True)
# Fume enclosures: 2.5 m high with the sash opening from bench height, scaled about the floor centre.
for fe in [o for o in labs if o.name.startswith('Fume enclosure')]:
 lo,hi=bbox(fe);P=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
 grp=[o for o in labs if o is not fe and max(bbox(o)[1]-bbox(o)[0])<max(hi-lo)+.01 and all(lo[i]-.15<centre(o)[i]<hi[i]+.15 for i in range(3))]
 for o in [fe]+grp:xform(o,scaling(P,.62))
 print('SCALE fume enclosure',fe.name,'with',[o.name for o in grp],flush=True)
# QA sample cabinets: 2.2 m high, 0.9 m deep against the wall, with door seams and handles.
for sc in [o for o in labs if o.name.startswith('Sample storage')]:
 lo,hi=bbox(sc);c=(lo+hi)/2;along_x=(hi.x-lo.x)>=(hi.y-lo.y);(x0,x1),(y0,y1)=QA
 if along_x:
  at_hi=abs(y1-hi.y)<abs(lo.y-y0);P=Vector((c.x,hi.y if at_hi else lo.y,lo.z));xform(sc,scaling(P,(1,.9/(hi.y-lo.y),2.2/(hi.z-lo.z))))
 else:
  at_hi=abs(x1-hi.x)<abs(lo.x-x0);P=Vector((hi.x if at_hi else lo.x,c.y,lo.z));xform(sc,scaling(P,(.9/(hi.x-lo.x),1,2.2/(hi.z-lo.z))))
 lo,hi=bbox(sc);w=(hi.x-lo.x) if along_x else (hi.y-lo.y);n=max(2,round(w));step=w/n
 out=-1 if at_hi else 1;front=((lo.y if at_hi else hi.y) if along_x else (lo.x if at_hi else hi.x))
 def at(t,off):return Vector((t,front+out*off,0)) if along_x else Vector((front+out*off,t,0))
 start=lo.x if along_x else lo.y
 for i in range(1,n):
  p=at(start+i*step,.004);p.z=(lo.z+hi.z)/2
  box('V9 | Sample cabinet door seam',p,(.012,.008,hi.z-lo.z-.08) if along_x else (.008,.012,hi.z-lo.z-.08),seam)
 for i in range(n):
  p=at(start+(i+.5)*step+(step*.38 if i%2==0 else -step*.38),.025);p.z=lo.z+1.05
  box('V9 | Sample cabinet handle',p,(.025,.03,.32) if along_x else (.03,.025,.32),steel)
 print('SCALE sample cabinet',sc.name,'doors',n,flush=True)
# Lab benches: worktops at 0.92 m (they stood at 1.12 m). Everything on and above the bench frame moves down with
# it; the base cabinets, doors and pulls below it get shorter about the floor.
for bench in [o for o in labs if o.name.startswith('Laboratory bench')]:
 blo,bhi=bbox(bench)
 # One R&D bench had its worktop, cabinet doors and handles 0.92 m too low (buried in the cabinet and the floor).
 def inbench(o):c=centre(o);return blo.x-.15<c.x<bhi.x+.15 and blo.y-.15<c.y<bhi.y+.15
 sunk=[o for o in labs if inbench(o) and o.name.startswith(('Laboratory work surface','Laboratory cabinet door','Cabinet handle')) and bbox(o)[1].z<blo.z-.5]
 ws=[o for o in sunk if o.name.startswith('Laboratory work surface')]
 if ws:
  lift=bhi.z+.05-bbox(ws[0])[1].z
  for o in sunk:xform(o,Matrix.Translation(Vector((0,0,lift))))
  print('SCALE lab bench',bench.name,'buried worktop and doors raised',round(lift,2),[o.name for o in sunk],flush=True)
 top=max(bbox(o)[1].z for o in labs if o.name.startswith('Laboratory work surface') and abs(centre(o).x-centre(bench).x)<.5 and abs(centre(o).y-centre(bench).y)<.5)
 fz=floor_at(blo.x-.6,(blo.y+bhi.y)/2,blo.z,named=True) or floor_at(bhi.x+.6,(blo.y+bhi.y)/2,blo.z,named=True)
 drop=top-fz-.92
 if drop<.03:continue
 kz=(blo.z-drop-fz)/(blo.z-fz)
 for o in labs:
  c=centre(o);lo,hi=bbox(o)
  if not(blo.x-.15<c.x<bhi.x+.15 and blo.y-.15<c.y<bhi.y+.15) or c.z>fz+4:continue
  if lo.z>=blo.z-.02 or hi.z>blo.z+.12:xform(o,Matrix.Translation(Vector((0,0,-drop))))
  else:xform(o,scaling(Vector((c.x,c.y,fz)),(1,1,kz)))
 print('SCALE lab bench',bench.name,'worktop',round(top-fz,2),'->',round(top-fz-drop,2),flush=True)

# 4. Operations control room: the office kit back at real size, desk monitors at 27-inch on the lower desks.
lib=bpy.data.collections['LIBRARY | office']
desk=next(o for o in lib.all_objects if o.name.startswith('office_manager_desk'));dlo,dhi=bbox(desk);desk_h=dhi.z-dlo.z
MON=('Monitor stand','LCD bezel','LCD luminous surface','V6 | readable process interface','V6 | live trend cursor')
kit=[o for o in s.objects if o.instance_type=='COLLECTION' and o.instance_collection==lib and abs(o.scale.x-1)>.01]
for I in kit:
 O=I.matrix_world.translation.copy();f=I.scale.x
 mark(O-Vector((1.7,1.3,0)),O+Vector((1.7,1.3,2.4)))
 near=[o for o in s.objects if not o.hide_render and o.name.startswith(MON) and abs(centre(o).x-O.x)<1.7 and abs(centre(o).y-O.y)<1.2 and O.z<centre(o).z<O.z+2]
 stands=[o for o in near if o.name.startswith('Monitor stand')]
 # The desk stands on the floor finish beneath it (some stood 3-8 cm above it).
 fz=max(z for z in (floor_at(O.x+dx,O.y+dy,O.z+.5,named=True) for dx in (-.9,.9) for dy in (-.5,.5)) if z is not None)
 I.scale=(1,1,1);I.location.z+=fz-O.z;top=fz+desk_h
 if not stands:continue
 feet=[Vector((centre(o).x,centre(o).y,bbox(o)[0].z)) for o in stands];M=sum(feet,Vector())/len(feet)
 Mn=O+(Vector((M.x,M.y,O.z))-O)/f
 for st,F in zip(stands,feet):
  bez=[o for o in near if o.name.startswith('LCD bezel') and bbox(o)[0].x-.01<=F.x<=bbox(o)[1].x+.01 and bbox(o)[0].y-.2<=F.y<=bbox(o)[1].y+.2]
  grp=[st];k=.555
  if bez:
   blo,bhi=bbox(bez[0]);k=.64/max(bhi.x-blo.x,bhi.y-blo.y)   # a 27-inch screen
   grp+=[o for o in near if not o.name.startswith('Monitor stand') and all(blo[i]-.02<=centre(o)[i]<=bhi[i]+.02 for i in range(3))]
  nF=Vector((Mn.x+(F.x-M.x)*.57,Mn.y+(F.y-M.y)*.57,top))
  T=Matrix.Translation(nF)@Matrix.Diagonal((k,k,k,1))@Matrix.Translation(-F)
  for o in grp:xform(o,T)
print('SCALE office kit instances back at 1.0 and on the floor:',len(kit),flush=True)
# The kit's desk phone was modelled at about 1.5x (40 cm deep); every instance follows the library object.
phone=[o for o in lib.all_objects if o.name.startswith('YealinkT58Pro')];top_level=[o for o in phone if o.parent not in phone]
plo,phi=union(phone);P=Vector(((plo.x+phi.x)/2,(plo.y+phi.y)/2,plo.z))
for o in top_level:o.matrix_world=scaling(P,.65)@o.matrix_world
print('SCALE desk phone',[o.name for o in top_level],flush=True)
# Second-floor meeting desks (0.86 m) and their chairs (0.59 m seats): uniform scale about the floor beneath each.
def floor_group(anchor,radius,zspan,target,prefixes=None):
 lo,hi=bbox(anchor);c=(lo+hi)/2;fz=floor_at(c.x+radius+.4,c.y,lo.z,named=True) or floor_at(c.x-radius-.4,c.y,lo.z,named=True)
 if fz is None or hi.z-fz<=target+.02:return 0
 k=target/(hi.z-fz);P=Vector((c.x,c.y,fz))
 grp=[o for o in s.objects if not o.hide_render and o.type in('MESH','CURVE','FONT') and abs(centre(o).x-c.x)<radius and abs(centre(o).y-c.y)<radius and fz<centre(o).z<hi.z+zspan and max(bbox(o)[1]-bbox(o)[0])<3.2 and (prefixes is None or o.name.startswith(prefixes))]
 for o in grp:xform(o,scaling(P,k))
 return len(grp)
n=sum(floor_group(o,1.5,.8,.75) for o in s.objects if o.name.startswith('Operations desk top') and not o.hide_render)
m=sum(floor_group(o,.45,.9,.46,('Upholstered','Chair')) for o in s.objects if o.name.startswith('Upholstered seat') and not o.hide_render)
print('SCALE meeting desks and chairs, objects',n,m,flush=True)

# 5. Mechanical transfer conveyors: a 1.8 m casing (rollers and cover to match), centred on the same line.
for cv in [o for o in s.objects if o.name.startswith('Enclosed transfer conveyor') and not o.hide_render]:
 lo,hi=bbox(cv);c=(lo+hi)/2;wide_x=(hi.x-lo.x)<(hi.y-lo.y);w=(hi.x-lo.x) if wide_x else (hi.y-lo.y);k=1.8/w
 def on(o):
  a,b=bbox(o);m=(a+b)/2;return lo.x-.5<m.x<hi.x+.5 and lo.y-.5<m.y<hi.y+.5 and m.z<hi.z+1.2
 grp=[cv]+[o for o in s.objects if not o.hide_render and o.name.startswith(('Conveyor cover','Visible transfer roller')) and on(o)]
 for o in grp:xform(o,scaling(c,(k,1,1) if wide_x else (1,k,1)))
 print('SCALE conveyor',cv.name,'width',round(w,2),'-> 1.8 with',len(grp)-1,'parts',flush=True)

# 6. Warehouse racking: four standard pallets in place of each oversized load, upright frames at 3.3 m bays.
rng=random.Random(28)
loads=[o for o in s.objects if o.name.startswith('Contained material pallet') and not o.hide_render]
for L in loads:
 lo,hi=bbox(L);base=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z));W=L.matrix_world.copy();mark(lo,hi)
 for i,(dx,dy) in enumerate(((-.62,-.72),(.62,-.72),(-.62,.72),(.62,.72))):
  o=L if i==0 else copy_of(L)
  S=Matrix.Diagonal((1.0/(hi.x-lo.x),1.2/(hi.y-lo.y),rng.uniform(1.15,1.55)/(hi.z-lo.z),1))
  o.matrix_world=Matrix.Translation(base+Vector((dx,dy,0)))@S@Matrix.Translation(-base)@W
  if rng.random()<.07:o.hide_render=True;o.hide_viewport=True
uprights=[o for o in s.objects if o.name.startswith('Warehouse rack upright') and not o.hide_render]
U=uprights[0];ulo,uhi=bbox(U);uc=(ulo+uhi)/2;hw=(uhi.x-ulo.x)/2;hd=(uhi.y-ulo.y)/2
runs=sorted({(round(bbox(o)[0].x,2),round(bbox(o)[1].x,2),round(bbox(o)[0].y,2),round(bbox(o)[1].y,2)) for o in s.objects if o.name.startswith('Pallet rack shelf') and not o.hide_render})
n=0
for (x0,x1,y0,y1) in runs:
 for i in range(4):
  x=x0+hw+i*(x1-x0-2*hw)/3
  for y in (y0+hd,y1-hd):
   u=copy_of(U)
   u.matrix_world=Matrix.Translation(Vector((x,y,uc.z))-uc)@U.matrix_world;n+=1
 mark(Vector((x0,y0,ulo.z)),Vector((x1,y1,uhi.z)))
print('SCALE warehouse loads',len(loads),'rack runs',len(runs),'new uprights',n,flush=True)

s['v9_scale_regions']=json.dumps(regions)
print('SCALE done, changed regions',len(regions),flush=True)
