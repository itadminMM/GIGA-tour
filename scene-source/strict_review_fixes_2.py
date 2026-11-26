"""More fixes from the strict independent review (29 October), applied after strict_review_fixes.py.

D. Chemical hall supports: the CR-201/CR-202 forced-circulation heaters stood a metre above the floor with nothing
   under them, and each circulation pump and its return pipe hung in the air. Each heater gets four braced legs on
   base plates, each pump a concrete plinth with a steel cradle, each return pipe two pipe stands with clamp bands,
   and the vessels' structural legs, which stopped 4 cm short of the floor, get base plates with anchor bolts.
E. Mechanical hall conveyors: each enclosed transfer conveyor rested on two solid blocks with a 12 m span between
   them; the blocks give way to steel trestles (two legs, a cross beam and base plates) about every 2.5 m between the
   shredder skids.
F. Dust extraction: each shredder's riser ran up through its main and on for 3.5 m to an open end. It now stops in a
   flanged branch under the main, at a duct size below the main's, with a flange where it leaves the hopper; and the
   mains' end caps, placed 4.5 m above the mains, close the mains' ends.
G. Operations control room: the video wall goes onto the back wall (it stood 2.3 m in front of it), the fire cabinets
   into the gaps between its screens and onto a west pier, and three console rows (18 operator positions with two
   process monitors each) face the wall in place of a scattered grid of executive desks; two of those stay as
   supervisors' desks.
H. Laboratory sinks are recessed stainless bowls cut into the worktop (one had been left inside its bench), and the
   lab stools have a thin upholstered seat, a gas column, a foot ring and a five-star base.
I. Smaller items: the chemical hall's red station boxes become proper wall fire cabinets, the two interior banners go
   onto their walls, the bulk bags get matte webbing, black mass dust and a heaped load, orphaned ventilation slots
   left beside resized balances are removed, and chromatography solvent lines are smooth tubes.
K. Laboratories: QA/QC sample storage back against the wall, each QA/QC bench furnished with the R&D instrument set,
   knee spaces under the worktop at every stool, and the empty entrance half of R&D filled with a fourth bench row,
   four more benches and tall storage on both side walls.
J. Landscape: rolling scrubland terrain with scattered bushes and trees replaces the flat parcel patchwork beyond the
   fence; the entrance road and the railway run on to the horizon. The window glazing is clear instead of fogged.

Changed regions go to the scene's 'v9_strict2_regions' for changed_frames.py --key v9_strict2_regions.
"""
import bpy,bmesh,math,json,re,random
from mathutils import Vector,Matrix

s=bpy.context.scene
if s.get('v9_strict2_fixed'):raise RuntimeError('strict_review_fixes_2.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
VL=next(l for l in s.view_layers if l.use)
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
def hide(o):mark(*bbox(o));o.hide_render=True;o.hide_viewport=True
col=bpy.data.collections.new('V9 | Strict review supports');s.collection.children.link(col)
STEEL=bpy.data.materials['Equipment | fabricated steel'];CONC=bpy.data.materials['V5 | Precast concrete plinth'];GALV=bpy.data.materials['V9 galvanised steel']

def box(name,lo,hi,mat,bevel=0):
 lo,hi=Vector(lo),Vector(hi);me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
 bmesh.ops.transform(bm,matrix=Matrix.Diagonal((*(hi-lo),1)),verts=bm.verts);bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(name,me);col.objects.link(o);me.materials.append(mat);o.matrix_world=Matrix.Translation((lo+hi)/2)
 if bevel:m=o.modifiers.new('Chamfer','BEVEL');m.width=bevel;m.segments=1;m.limit_method='ANGLE'
 mark(lo,hi);return o
def cyl(name,c,r,depth,mat,axis='Z',seg=24):
 me=bpy.data.meshes.new(name);bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=depth)
 if axis!='Z':bmesh.ops.rotate(bm,verts=bm.verts,cent=(0,0,0),matrix=Matrix.Rotation(math.pi/2,3,'Y' if axis=='X' else 'X'))
 for f in bm.faces:f.smooth=len(f.verts)==4
 bm.to_mesh(me);bm.free();o=bpy.data.objects.new(name,me);col.objects.link(o);me.materials.append(mat);o.matrix_world=Matrix.Translation(c)
 lo,hi=bbox(o);mark(lo,hi);return o
def ray(p,d,skip=()):
 # The first render-visible surface along a ray, ignoring the named objects.
 dg=VL.depsgraph;p=Vector(p);d=Vector(d).normalized()
 for _ in range(20):
  ok,loc,n,i,ob,m=s.ray_cast(dg,p,d,distance=40)
  if not ok:return None,None
  oo=ob.original
  if not oo.hide_render and oo.name not in skip and oo.users_collection[0]!=col:return loc,oo
  p=loc+d*.0005
 return None,None
def floor_z(x,y,top):loc,o=ray((x,y,top),(0,0,-1));return loc.z if loc else None

# D. Chemical hall supports.
VL.depsgraph.update()
for tag in ('CR-201','CR-202'):
 heater=bpy.data.objects[f'{tag} external heater'];pump=bpy.data.objects[f'{tag} circulation drive housing'];pipe=bpy.data.objects[f'{tag} forced circulation return']
 hlo,hhi=bbox(heater);c=(hlo+hhi)/2;fz=floor_z(c.x+1.6,c.y+1.6,hlo.z-.05)
 # Heater: four legs under the shell (their tops found by casting up to the heater bottom), ties low between them.
 d=.85;tops=[]
 for sx in(-1,1):
  for sy in(-1,1):
   x,y=c.x+sx*d,c.y+sy*d;hit,_=ray((x,y,fz+.1),(0,0,1),skip={pipe.name});top=hit.z if hit and hit.z<hlo.z+.4 else hlo.z
   box(f'{tag} heater leg',(x-.1,y-.1,fz+.025),(x+.1,y+.1,top+.02),STEEL);box(f'{tag} heater leg base plate',(x-.2,y-.2,fz),(x+.2,y+.2,fz+.025),STEEL)
   for bx in(-.14,.14):
    for by in(-.14,.14):cyl(f'{tag} heater anchor bolt',(x+bx,y+by,fz+.04),.016,.05,GALV,seg=8)
 for sx in(-1,1):box(f'{tag} heater leg tie',(c.x+sx*d-.04,c.y-d,fz+.36),(c.x+sx*d+.04,c.y+d,fz+.44),STEEL)
 for sy in(-1,1):box(f'{tag} heater leg tie',(c.x-d,c.y+sy*d-.04,fz+.36),(c.x+d,c.y+sy*d+.04,fz+.44),STEEL)
 # Pump: concrete plinth, two channel rails, two saddles up to the motor.
 plo,phi=bbox(pump);pc=(plo+phi)/2
 box(f'{tag} circulation pump plinth',(plo.x-.3,plo.y-.25,fz),(phi.x+.3,phi.y+.25,fz+.2),CONC,bevel=.015)
 for sx in(-1,1):box(f'{tag} circulation pump base rail',(pc.x+sx*.38-.05,plo.y-.1,fz+.2),(pc.x+sx*.38+.05,phi.y+.1,fz+.3),STEEL)
 for y in(plo.y+.25,phi.y-.25):box(f'{tag} circulation pump saddle',(pc.x-.45,y-.06,fz+.3),(pc.x+.45,y+.06,plo.z+.03),STEEL)
 # Return pipe: two stands on its horizontal run, one either side of the pump.
 r=pipe.data.bevel_depth;pts=[pipe.matrix_world@p.co.xyz for p in pipe.data.splines[0].points];run=[p for p in pts if abs(p.z-min(q.z for q in pts))<.01]
 x0,x1=min(p.x for p in run),max(p.x for p in run);pz=run[0].z;py=run[0].y
 for x in((x0+plo.x)/2,(phi.x+min(x1,hlo.x))/2):
  box(f'{tag} pipe stand base plate',(x-.15,py-.15,fz),(x+.15,py+.15,fz+.02),STEEL)
  box(f'{tag} pipe stand post',(x-.075,py-.075,fz+.02),(x+.075,py+.075,pz-r-.13),STEEL)
  box(f'{tag} pipe stand bearing plate',(x-.15,py-.28,pz-r-.13),(x+.15,py+.28,pz-r-.1),STEEL)
  box(f'{tag} pipe shoe',(x-.08,py-.14,pz-r-.1),(x+.08,py+.14,pz-r+.02),STEEL)
  cyl(f'{tag} pipe clamp band',(x,py,pz),r+.015,.06,GALV,axis='X',seg=32)
print('STRICT2 chemical heaters, pumps and return pipes supported',flush=True)
# Structural legs that stop short of the floor get base plates.
n=0
for o in [o for o in s.objects if 'structural leg' in o.name and not o.hide_render and o.type=='MESH']:
 lo,hi=bbox(o);c=(lo+hi)/2;fz=floor_z(c.x+.3,c.y+.3,lo.z-.01)
 if fz is None or not .003<lo.z-fz<.12:continue
 w=max(hi.x-lo.x,hi.y-lo.y)/2+.12
 box('Structural leg base plate',(c.x-w,c.y-w,fz),(c.x+w,c.y+w,lo.z+.002),STEEL)
 for bx in(-1,1):
  for by in(-1,1):cyl('Structural leg anchor bolt',(c.x+bx*(w-.05),c.y+by*(w-.05),lo.z+.02),.018,.05,GALV,seg=8)
 n+=1
print('STRICT2 structural legs given base plates',n,flush=True)

# E. Conveyor trestles.
blocks=[o for o in s.objects if o.name.startswith('Conveyor support') and not o.hide_render]
for o in blocks:hide(o)
VL.depsgraph.update();n=0
for cv in [o for o in s.objects if o.name.startswith('Enclosed transfer conveyor') and not o.hide_render]:
 lo,hi=bbox(cv);xc=(lo.x+hi.x)/2;fz=floor_z(xc+1.3,(lo.y+hi.y)/2,lo.z-.01)
 # The free stretch of floor under the casing (its ends rest on the shredder skids).
 free=[]
 y=lo.y+.1
 while y<hi.y-.1:
  ok=all((floor_z(xc+dx,y,lo.z-.01) or 99)<fz+.05 for dx in(-.78,.78))
  if ok:free.append(y)
  y+=.1
 ya,yb=min(free)+.25,max(free)-.25;k=max(2,math.ceil((yb-ya)/2.6)+1)
 for i in range(k):
  y=ya+(yb-ya)*i/(k-1)
  for sx in(-1,1):
   x=xc+sx*.78;box('Conveyor trestle leg',(x-.05,y-.05,fz+.015),(x+.05,y+.05,lo.z-.12),STEEL);box('Conveyor trestle base plate',(x-.11,y-.11,fz),(x+.11,y+.11,fz+.015),STEEL)
  box('Conveyor trestle cross beam',(xc-.88,y-.06,lo.z-.12),(xc+.88,y+.06,lo.z),STEEL);n+=1
print('STRICT2 conveyor blocks removed',len(blocks),'trestles',n,flush=True)

# F. Dust extraction risers and the mains' end caps.
mains=[o for o in s.objects if o.name.startswith('Dust extraction main') and not o.hide_render]
mz={round((o.matrix_world@o.data.splines[0].points[0].co.xyz).x,1):o for o in mains}
n=0
for d in [o for o in s.objects if o.name.endswith('extraction duct') and o.type=='CURVE' and not o.hide_render]:
 mark(*bbox(d))
 if d.data.users>1:d.data=d.data.copy()
 cu=d.data;old=cu.splines[0];W=d.matrix_world;pts=[W@p.co.xyz for p in old.points]
 riser_x=pts[next(i for i,p in enumerate(pts) if p.z>=11.5)].x;main=min(mains,key=lambda m:abs(bbox(m)[0].x+bbox(m)[1].x-2*riser_x))
 top=(main.matrix_world@main.data.splines[0].points[0].co.xyz).z
 keep=pts[:next(i for i,p in enumerate(pts) if p.z>=11.5)+1]+[Vector((riser_x,pts[0].y,top-.25))]
 sp=cu.splines.new('POLY');sp.points.add(len(keep)-1)
 for p,v in zip(sp.points,keep):p.co=(*(W.inverted()@v),1)
 cu.splines.remove(old);cu.bevel_depth=.35
 cyl('Extraction branch flange',(riser_x,pts[0].y,top-main.data.bevel_depth-.05),.43,.06,GALV)
 hit,_=ray(pts[0]+Vector((-1.5,0,0)),(1,0,0),skip={d.name})
 if hit:cyl('Extraction hopper flange',(hit.x-.03,pts[0].y,pts[0].z),.43,.06,GALV,axis='X')
 mark(*bbox(d));n+=1
for o in s.objects:
 if o.name.startswith(('V9 | Duct end cap','V9 | Duct end flange')):
  m=min(mains,key=lambda m:abs(bbox(m)[0].x-o.matrix_world.translation.x+.52))
  mark(*bbox(o));o.location.z=(m.matrix_world@m.data.splines[0].points[0].co.xyz).z;mark(*bbox(o))
print('STRICT2 extraction risers ended in their mains',n,flush=True)

# G. Operations control room (floor 7.05 m).
F=7.05
def union(objs):
 bs=[bbox(o) for o in objs];return Vector([min(b[0][i] for b in bs) for i in range(3)]),Vector([max(b[1][i] for b in bs) for i in range(3)])
def move(objs,M):
 for o in objs:mark(*bbox(o));o.matrix_world=M@o.matrix_world;mark(*bbox(o))
def near(c,names,rxy,dz=(-.4,.4)):
 return [o for o in s.objects if not o.hide_render and o.name.startswith(names) and ((lambda b:((b[0]+b[1])/2-c).xy.length<rxy and dz[0]<((b[0]+b[1])/2).z-c.z<dz[1])(bbox(o)))]
# The video wall stood 2.3 m in front of the back wall with nothing holding it: it goes onto the wall.
wall=[o for o in s.objects if not o.hide_render and o.type=='MESH' and (lambda b:-6<b[0].x and b[1].x<26 and -136.5<b[0].y and b[1].y<-136.2 and 8.4<b[0].z and b[1].z<11.8)(bbox(o))]
face,_=ray((12,-140,8),(0,1,0));move(wall,Matrix.Translation((0,face.y-.005-union(wall)[1].y,0)))
print('STRICT2 video wall onto the back wall',len(wall),flush=True)
# Fire cabinets: two into the gaps between the screens, the third onto a pier of the west wall.
def cabinet(name):
 base=bpy.data.objects[name];c=(lambda b:(b[0]+b[1])/2)(bbox(base))
 return [base]+[o for o in near(c,('V9 | Fire equipment cabinet','FIRE'),.8,(-1,1)) if o.name.startswith('V9 | Fire equipment cabinet') or (o.type=='FONT' and o.data.body.strip()=='FIRE')]
gaps=sorted(((bbox(a)[1].x+bbox(b)[0].x)/2 for a,b in zip(*(lambda w:(w,w[1:]))(sorted([o for o in wall if o.name.startswith('LCD bezel')],key=lambda o:bbox(o)[0].x)))))
for name,x in zip(('Fire equipment cabinet.025','Fire equipment cabinet.023'),gaps):
 g=cabinet(name);move(g,Matrix.Translation((x-(union(g)[0].x+union(g)[1].x)/2,0,0)))
g=cabinet('Fire equipment cabinet.026');lo,hi=union(g);c=(lo+hi)/2
pier=bpy.data.objects['V5 | Side mineral pier.003'];plo,phi=bbox(pier)
move(g,Matrix.Translation(c)@Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Translation(-c))
lo,hi=union(g);move(g,Matrix.Translation((phi.x+.003-lo.x,(plo.y+phi.y)/2-(lo.y+hi.y)/2,0)))
# Three console rows facing the video wall replace the grid of executive desks: three operator positions per console,
# each with two process monitors (the room's own, and copies of them for the third row), a keyboard, a mouse and a task
# chair from the office kit.
WT=bpy.data.materials.new('V9 console worktop');WT.diffuse_color=(.05,.055,.06,1)
BODY=bpy.data.materials.new('V9 console body');BODY.diffuse_color=(.36,.38,.4,1)
for m,(col_,rough) in ((WT,((.03,.032,.035,1),.5)),(BODY,((.16,.17,.18,1),.55))):
 m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=col_;b.inputs['Roughness'].default_value=rough
GRAPH=bpy.data.materials['V3 | Graphite powder coat']
lib=bpy.data.collections['LIBRARY | office']
def lib_obj(n):return next(o for o in lib.all_objects if o.name==n)
CHAIR,KEYB,MOUSE=lib_obj('ikea_markus.001'),lib_obj('keyboard.001'),lib_obj('mouse.001')
def place_lib(src,O,shift):
 o=src.copy();o.name='V9 | Console '+src.name.split('.')[0];o.parent=None;col.objects.link(o)
 o.matrix_world=Matrix.Translation(O)@Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation(shift)@src.matrix_world;mark(*bbox(o));return o
mons=[]
for b in sorted([o for o in s.objects if o.name.startswith('LCD bezel') and not o.hide_render and o not in wall and -8<bbox(o)[0].x<27 and -176<bbox(o)[0].y<-134 and F<bbox(o)[0].z<9],key=lambda o:(bbox(o)[0].y,bbox(o)[0].x)):
 lo,hi=bbox(b);c=(lo+hi)/2
 parts=[b]+[o for o in near(c,('LCD luminous surface','V6 | readable process interface','V6 | live trend cursor','Monitor stand'),.36,(-.4,.1))]
 mons.append(parts)
ROWS,CONSOLES,PITCH=(-146.0,-152.5,-159.0),((5.6,12.2),(13.8,20.4)),2.2
pos=[(x0+PITCH*(i+.5),yf) for yf in ROWS for x0,x1 in CONSOLES for i in range(3)]
for yf in ROWS:
 for x0,x1 in CONSOLES:
  box('V9 | Console worktop',(x0,yf,F+.717),(x1,yf+.9,F+.752),WT,bevel=.008)
  box('V9 | Console rear housing',(x0,yf+.9,F),(x1,yf+1.2,F+.86),BODY,bevel=.006)
  box('V9 | Console plinth',(x0+.04,yf+.88,F),(x1-.04,yf+.92,F+.08),WT)
  for x in (x0,x1-.04):box('V9 | Console end panel',(x,yf+.02,F),(x+.04,yf+.9,F+.717),BODY)
  for i in (1,2):x=x0+PITCH*i;box('V9 | Console leg panel',(x-.02,yf+.35,F),(x+.02,yf+.9,F+.717),BODY)
top=F+.752
for k,(x,yf) in enumerate(pos):
 O=Vector((x,yf,F))
 place_lib(CHAIR,O,Vector((.199,.0625,0)));place_lib(KEYB,O,Vector((-.0485,-.033,0)));place_lib(MOUSE,O,Vector((-.0485,-.033,0)))
 for j,dx in enumerate((-.33,.33)):
  if 2*k+j>=len(mons):
   src=mons[(2*k+j)%len(mons)];cp=[]
   for o in src:
    q=o.copy()
    for cl in o.users_collection:cl.objects.link(q)
    cp.append(q)
   mons.append(cp)
  parts=mons[2*k+j];blo,bhi=bbox(parts[0]);stand=next((o for o in parts if o.name.startswith('Monitor stand')),parts[0]);slo,shi=bbox(stand)
  move(parts,Matrix.Translation((x+dx-(blo.x+bhi.x)/2,yf+.6-blo.y,top-slo.z)))
  slo,shi=bbox(stand);sc=(slo+shi)/2;box('V9 | Console monitor foot',(sc.x-.12,sc.y-.09,top),(sc.x+.12,sc.y+.08,top+.012),GRAPH,bevel=.004)
# Two of the executive desks stay as shift supervisors' desks behind the rows; the other ten go.
ws=sorted([o for o in s.objects if o.name.startswith('V4 | Selected workstation') and not o.hide_render],key=lambda o:o.name)
for o,x in zip(ws[:2],(9,18)):
 mark(o.matrix_world.translation-Vector((1.3,1,0)),o.matrix_world.translation+Vector((1.3,1,1.4)))
 M=o.matrix_world.copy();M.translation=(x,-165.5,F);o.matrix_world=M;mark(Vector((x-1.3,-166.5,F)),Vector((x+1.3,-164.5,F+1.4)))
for o in ws[2:]:p=o.matrix_world.translation;mark(p-Vector((1.3,1,0)),p+Vector((1.3,1,1.4)));o.hide_render=True;o.hide_viewport=True
print('STRICT2 control room consoles',len(ROWS)*len(CONSOLES),'positions',len(pos),'monitors',len(mons),flush=True)

# H. Laboratory sinks and stools.
SS=bpy.data.materials['Equipment | brushed stainless.003']
def sink_bowl(name,c,top,w=.6,d=.45,depth=.22,rim=.06):
 # A drawn stainless bowl with a flat rim on the worktop and a drain at the bottom.
 me=bpy.data.meshes.new(name);bm=bmesh.new()
 def ring(hw,hd,z):return [bm.verts.new((sx*hw,sy*hd,z)) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
 outer=ring(w/2+rim,d/2+rim,.003);inner=ring(w/2,d/2,.003);lip=ring(w/2,d/2,-.01);bot=ring(w/2-.03,d/2-.03,-depth)
 for a,b in ((outer,inner),(inner,lip),(lip,bot)):
  for i in range(4):bm.faces.new((a[i],a[(i+1)%4],b[(i+1)%4],b[i]))
 bm.faces.new(bot[::-1]);bmesh.ops.bevel(bm,geom=[e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z)>.05 and max(v.co.z for v in e.verts)<-.005],offset=.035,segments=4,affect='EDGES')
 bm.to_mesh(me);bm.free();o=bpy.data.objects.new(name,me);col.objects.link(o);me.materials.append(SS);o.matrix_world=Matrix.Translation((c.x,c.y,top))
 for f in me.polygons:f.use_smooth=True
 m=o.modifiers.new('Shell','SOLIDIFY');m.thickness=.0015;mark(*bbox(o));return o
n=0
for sur in [o for o in s.objects if o.name.startswith('Inset sink surround') and not o.hide_render]:
 lo,hi=bbox(sur);c=(lo+hi)/2
 hit,surface=ray((c.x+.6,c.y,3.5),(0,0,-1),skip={sur.name});top=hit.z
 basin=min((o for o in s.objects if o.name.startswith('Inset sink basin') and not o.hide_render),key=lambda o:((bbox(o)[0]+bbox(o)[1])/2-c).length)
 tap=min((o for o in s.objects if o.name.startswith('Laboratory faucet') and not o.hide_render),key=lambda o:((bbox(o)[0]+bbox(o)[1])/2-c).xy.length)
 hide(sur);hide(basin)
 # One sink had been left inside its bench (73 cm below the worktop), its tap with it.
 tlo,thi=bbox(tap);move([tap],Matrix.Translation((0,0,top-tlo.z)))
 sink_bowl('V9 | Laboratory sink bowl',c,top)
 cyl('V9 | Laboratory sink drain',(c.x,c.y,top-.218),.035,.004,GALV,seg=20)
 cut=box('V9 | Laboratory sink cutout',(c.x-.3,c.y-.225,top-.3),(c.x+.3,c.y+.225,top+.05),SS);cut.hide_render=True;cut.display_type='BOUNDS'
 for o in {surface,ray((c.x+.6,c.y,top-.001),(0,0,-1),skip={surface.name})[1]}:
  if o is None:continue
  m=o.modifiers.new('Sink opening','BOOLEAN');m.operation='DIFFERENCE';m.object=cut;m.solver='EXACT'
 n+=1
print('STRICT2 lab sinks recessed',n,flush=True)
# Stools: a thin upholstered seat on a gas column, a foot ring and a five-star base on glides, instead of a puck.
NAVY,CHROME=bpy.data.materials['navy'],bpy.data.materials['V9 instrument chrome'];BLACK=bpy.data.materials['V5 | EPDM seals and rubber']
def stool_mesh():
 me=bpy.data.meshes.new('V9 | Lab stool');bm=bmesh.new()
 def add(fn,mi,**kw):
  g=fn(bm,**kw);vs=g['verts'];fs={f for v in vs for f in v.link_faces}
  for f in fs:f.material_index=mi
  return vs
 def tube(r,z0,z1,mi,seg=24):
  vs=add(bmesh.ops.create_cone,mi,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=z1-z0);bmesh.ops.translate(bm,verts=vs,vec=(0,0,(z0+z1)/2))
 # seat cushion with a rounded edge, seat pan beneath it
 vs=add(bmesh.ops.create_cone,0,cap_ends=True,segments=40,radius1=.185,radius2=.185,depth=.06);bmesh.ops.translate(bm,verts=vs,vec=(0,0,.65))
 bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.verts[0] in vs and e.verts[1] in vs and abs(e.verts[0].co.z-e.verts[1].co.z)<1e-4],offset=.02,segments=3,affect='EDGES')
 tube(.15,.605,.622,2);tube(.026,.2,.61,1,16);tube(.034,.08,.36,2,16)
 tor=bmesh.ops.create_circle(bm,cap_ends=False,segments=40,radius=.2)['verts'];bmesh.ops.translate(bm,verts=tor,vec=(0,0,.42))
 ring=bmesh.ops.extrude_edge_only(bm,edges=[e for e in bm.edges if e.verts[0] in tor and e.verts[1] in tor])
 for v in [g for g in ring['geom'] if isinstance(g,bmesh.types.BMVert)]:v.co.z+=.022
 for f in {f for v in tor for f in v.link_faces}:f.material_index=1
 for a in range(3):
  t=a*2*math.pi/3;sp=add(bmesh.ops.create_cube,1,size=1);bmesh.ops.scale(bm,vec=(.17,.016,.016),verts=sp);bmesh.ops.translate(bm,verts=sp,vec=(.115,0,.43));bmesh.ops.rotate(bm,verts=sp,cent=(0,0,0),matrix=Matrix.Rotation(t,3,'Z'))
 for a in range(5):
  t=a*2*math.pi/5;lg=add(bmesh.ops.create_cube,1,size=1);bmesh.ops.scale(bm,vec=(.27,.04,.028),verts=lg)
  bmesh.ops.rotate(bm,verts=lg,cent=(0,0,0),matrix=Matrix.Rotation(.12,3,'Y'));bmesh.ops.translate(bm,verts=lg,vec=(.15,0,.07));bmesh.ops.rotate(bm,verts=lg,cent=(0,0,0),matrix=Matrix.Rotation(t,3,'Z'))
  gl=add(bmesh.ops.create_cone,2,cap_ends=True,segments=12,radius1=.022,radius2=.022,depth=.045);bmesh.ops.translate(bm,verts=gl,vec=(.27*math.cos(t),.27*math.sin(t),.0225))
 tube(.045,.04,.11,1,20)
 bm.to_mesh(me);bm.free()
 for m in (NAVY,CHROME,BLACK):me.materials.append(m)
 for f in me.polygons:f.use_smooth=f.material_index!=1 or len(f.vertices)!=4
 return me
SM=stool_mesh();n=0
rnd=random.Random(7)
for seat in [o for o in s.objects if re.match(r'Laboratory stool(\.\d+)?$',o.name) and not o.hide_render]:
 lo,hi=bbox(seat);c=(lo+hi)/2
 parts=[seat]+near(Vector((c.x,c.y,c.z-.3)),('Stool leg','V9 | Lab stool base'),.12,(-.5,.5))
 fz=min(bbox(o)[0].z for o in parts)
 for o in parts:hide(o)
 o=bpy.data.objects.new('V9 | Lab stool',SM);col.objects.link(o);o.matrix_world=Matrix.Translation((c.x,c.y,fz))@Matrix.Rotation(rnd.uniform(0,2*math.pi),4,'Z');mark(*bbox(o));n+=1
print('STRICT2 lab stools rebuilt',n,flush=True)

# I. Smaller defects.
# Chemical hall: the three plain red station boxes become the same fire equipment cabinets as the other halls.
proto=cabinet('Fire equipment cabinet.024');n=0   # the atrium's, with its door, vision panel and FIRE label
plo,phi=union(proto);door=next(o for o in proto if o.name.startswith('V9 | Fire equipment cabinet door') and 'seam' not in o.name)
f=((lambda b:(b[0]+b[1])/2)(bbox(door))-(plo+phi)/2).xy;f=Vector((round(f.x/max(abs(f.x),abs(f.y))),round(f.y/max(abs(f.x),abs(f.y)))))   # the way its door faces
for st in [o for o in s.objects if re.match(r'Wall emergency station(\.\d+)?$',o.name) and not o.hide_render]:
 lo,hi=bbox(st);c=(lo+hi)/2;d=Vector((-1 if c.x<80 else 1,0,0))   # towards its wall
 old=[st]+[o for o in near(c,('FIRE',),.9,(-1,1.2)) if o.type=='FONT' and o.data.body.strip()=='FIRE']
 g=[]
 for o in proto:
  k=o.copy()
  if o.type=='FONT':k.data=o.data.copy()
  for cl in o.users_collection:cl.objects.link(k)
  g.append(k)
 glo,ghi=union(g);gc=(glo+ghi)/2;a=math.atan2(-d.y,-d.x)-math.atan2(f.y,f.x)
 for k in g:k.matrix_world=Matrix.Translation(gc)@Matrix.Rotation(a,4,'Z')@Matrix.Translation(-gc)@k.matrix_world
 glo,ghi=union(g);back=hi.x if d.x>0 else lo.x;gback=ghi.x if d.x>0 else glo.x
 for k in g:k.matrix_world=Matrix.Translation((back-gback,c.y-(glo.y+ghi.y)/2,lo.z-glo.z))@k.matrix_world;mark(*bbox(k))
 for o in old:hide(o)
 n+=1
print('STRICT2 chemical stations replaced by wall cabinets',n,flush=True)
# Banners hung 0.75 m off their walls.
for name in ('R&D  /  PROCESS INNOVATION','PRE-PROCESSING  /  MATERIAL SEPARATION'):
 o=bpy.data.objects[name];lo,hi=bbox(o);c=(lo+hi)/2;hit,_=ray(c+Vector((0,.05,0)),(0,1,0),skip={name})
 move([o],Matrix.Translation((0,hit.y-.02-hi.y,0)))
# Bulk bags: matte webbing loops, and black mass dust worked into the woven fabric, heaviest at the base.
web=bpy.data.materials['V9 FIBC webbing'].node_tree.nodes;b=next(n for n in web if n.type=='BSDF_PRINCIPLED')
b.inputs['Roughness'].default_value=.88;b.inputs['Specular IOR Level'].default_value=.25
mt=bpy.data.materials['V9 FIBC woven polypropylene'].node_tree;b=next(n for n in mt.nodes if n.type=='BSDF_PRINCIPLED');L=mt.links
src_link=next((l for l in L if l.to_socket==b.inputs['Base Color']),None)
tc=mt.nodes.new('ShaderNodeTexCoord');sep=mt.nodes.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sep.inputs[0])
noise=mt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=9;noise.inputs['Detail'].default_value=8;L.new(tc.outputs['Object'],noise.inputs['Vector'])
ramp=mt.nodes.new('ShaderNodeMapRange');ramp.inputs['From Min'].default_value=0;ramp.inputs['From Max'].default_value=.45;ramp.inputs['To Min'].default_value=.8;ramp.inputs['To Max'].default_value=0;L.new(sep.outputs['Z'],ramp.inputs['Value'])
mul=mt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';L.new(ramp.outputs[0],mul.inputs[0]);L.new(noise.outputs['Fac'],mul.inputs[1])
add=mt.nodes.new('ShaderNodeMath');add.operation='ADD';add.use_clamp=True;add.inputs[1].default_value=.1;L.new(mul.outputs[0],add.inputs[0])
mix=mt.nodes.new('ShaderNodeMix');mix.data_type='RGBA';A,B=mix.inputs[6],mix.inputs[7];B.default_value=(.035,.033,.03,1);L.new(add.outputs[0],mix.inputs[0])
if src_link:L.new(src_link.from_socket,A)
else:A.default_value=b.inputs['Base Color'].default_value
L.new(mix.outputs[2],b.inputs['Base Color'])
# The black mass read as flat grey lids from eye height: it heaps 12-15 cm above the rim, in lumps.
me=bpy.data.objects['V9 | FIBC black mass'].data;P=.122
for v in me.vertices:
 h=max(0,(v.co.z-(P+.97))/.07)
 if h>0:v.co.z=P+.97+.15*h**.8+.025*h*(math.sin(v.co.x*13+1.3)*math.cos(v.co.y*11)+.5*math.sin(v.co.x*29-v.co.y*23))
mass=bpy.data.objects['V9 | FIBC black mass']
if not mass.modifiers.get('soft'):m=mass.modifiers.new('soft','SUBSURF');m.levels=1;m.render_levels=2
for o in s.objects:
 if o.instance_type=='COLLECTION' and o.instance_collection and o.instance_collection.name=='V9 | FIBC black mass bag':p=o.matrix_world.translation;mark(p-Vector((.6,.6,0)),p+Vector((.6,.6,1.4)))
print('STRICT2 bulk bags: banners on their walls, webbing matte and dusted, black mass heaped',flush=True)
# Ventilation slots left beside instruments that were scaled down, touching nothing.
slots=[o for o in s.objects if o.name.startswith('V6 | Instrument ventilation slot') and not o.hide_render];n=0
boxes=[(q,bbox(q)) for q in s.objects if not q.hide_render and q.type=='MESH' and not q.name.startswith(('V6 | Instrument ventilation slot','Laboratory work surface','Laboratory bench'))]
for o in slots:
 lo,hi=bbox(o);lo,hi=lo-Vector((.004,)*3),hi+Vector((.004,)*3)
 if not any(all(b[0][i]<hi[i] and b[1][i]>lo[i] for i in range(3)) for q,b in boxes):hide(o);n+=1
print('STRICT2 orphaned ventilation slots removed',n,flush=True)
# Chromatography solvent lines were straight polylines that read as sticks: smooth curves through the same points.
for cu in {o.data for o in s.objects if o.name.startswith('V6 | Solvent capillary') and o.type=='CURVE'}:
 for sp in cu.splines:
  if sp.type=='POLY':sp.type='NURBS';sp.order_u=3;sp.use_endpoint_u=True;sp.resolution_u=12

# K. Laboratories (strict review items 11 and 12): fuller QA/QC benches, knee spaces at the stools, sample storage on the
# walls, and the empty entrance half of R&D filled with a fourth bench row, two more benches and wall storage.
def copy_objs(objs,M):
 got={}
 for o in objs:
  k=o.copy()
  if o.type=='FONT':k.data=o.data.copy()
  for cl in o.users_collection:cl.objects.link(k)
  k.matrix_world=M@o.matrix_world;got[o]=k
 for k in got.values():
  for md in k.modifiers:
   if md.type=='BOOLEAN' and md.object in got:md.object=got[md.object]
  if not k.hide_render:mark(*bbox(k))
 return list(got.values())
CUTTERS=('V9 | Laboratory sink cutout','V9 | Knee space cutter')
def region(x0,x1,y0,y1,z0=-1,z1=4,lo_z=None):
 out=[]
 for o in s.objects:
  if o.type not in('MESH','CURVE','FONT') or (o.hide_render and not o.name.startswith(CUTTERS)):continue
  lo,hi=bbox(o);c=(lo+hi)/2
  if x0<c.x<x1 and y0<c.y<y1 and z0<c.z<z1 and (lo_z is None or lo.z>=lo_z):out.append(o)
 return out
def wall_at(p,d):
 hit,_=ray(p,d);return hit
def cx(o):b=bbox(o);return (b[0].x+b[1].x)/2
# 1. QA/QC sample storage stood 1.1-1.5 m off the rear wall: back against it.
store=[o for o in s.objects if o.name.startswith(('Sample storage','V9 | Sample cabinet')) and not o.hide_render and bbox(o)[0].y>-8]
lo,hi=union(store);face=wall_at(((lo.x+hi.x)/2,hi.y+.05,2.0),(0,1,0))
move(store,Matrix.Translation((0,face.y-.005-hi.y,0)))
# 2. QA/QC benches had one instrument each: each gets the R&D instrument set (chromatography stack, reagents,
# microscope, balance) around its own spectrometer, and a second chromatography stack and microscope station on the
# bare ends of the bench.
RD=[o for o in region(99.4,108.6,-84.7,-83.3,lo_z=1.79) if not o.hide_render and not o.name.startswith(('Laboratory work surface','Laboratory bench','Laboratory faucet','V9 | Laboratory sink','LCD bezel','LCD luminous surface','V6 | readable process interface','V6 | live trend cursor','Lab display support','Inset sink'))]
main=[o for o in RD if not 103.1<cx(o)<104.9];endA=[o for o in RD if 100.5<cx(o)<102.4];endB=[o for o in RD if 105.8<cx(o)<107.45]
n=0
for yb in (-14,-24,-34):
 dy=yb+84;copy_objs(main,Matrix.Translation((6,dy,0)));copy_objs(endA,Matrix.Translation((-1.5,dy,-.05)));copy_objs(endB,Matrix.Translation((12,dy,-.05)));n+=1
print('STRICT2 QA/QC benches furnished',n,'instrument parts per bench',len(main)+len(endA)+len(endB),flush=True)
# 3. Knee spaces: the cabinet bay in front of each stool is left open under the worktop (its door and pulls removed),
# and the stool stands at the opening.
cabs=[o for o in s.objects if o.name.startswith('Laboratory cabinet') and not o.name.startswith('Laboratory cabinet door') and not o.hide_render and o.type=='MESH']
doors=[o for o in s.objects if o.name.startswith('Laboratory cabinet door') and not o.hide_render]
pulls=[o for o in s.objects if o.name.startswith(('Cabinet handle','Lab cabinet drawer pull')) and not o.hide_render]
cuts={};n=0
for st in [o for o in s.objects if o.name.startswith('V9 | Lab stool') and not o.hide_render and o.type=='MESH']:
 p=st.matrix_world.translation.copy()
 cand=[c for c in cabs if bbox(c)[0].x-.2<p.x<bbox(c)[1].x+.2 and abs((bbox(c)[0].y+bbox(c)[1].y)/2-p.y)<2.5]
 if not cand:continue
 cab=min(cand,key=lambda c:abs((bbox(c)[0].y+bbox(c)[1].y)/2-p.y));clo,chi=bbox(cab)
 sgn=-1 if p.y<clo.y else 1;front=clo.y if sgn<0 else chi.y
 fd=[d for d in doors if not d.hide_render and abs((bbox(d)[0].y+bbox(d)[1].y)/2-front)<.1 and clo.x<cx(d)<chi.x]
 if not fd:continue
 d=min(fd,key=lambda d:abs(cx(d)-p.x))
 if abs(cx(d)-p.x)>1.2:continue
 dlo,dhi=bbox(d);hide(d)
 for q in pulls:
  if not q.hide_render and dlo.x-.02<cx(q)<dhi.x+.02 and abs((bbox(q)[0].y+bbox(q)[1].y)/2-front)<.12:hide(q)
 cuts.setdefault(cab,[]).append((dlo.x-.005,dhi.x+.005,front,sgn))
 mark(*bbox(st));M=st.matrix_world.copy();M.translation=(cx(d),front+sgn*.32,p.z);st.matrix_world=M;mark(*bbox(st));n+=1
for cab,boxes in cuts.items():
 clo,chi=bbox(cab);bm=bmesh.new()
 for x0,x1,front,sgn in boxes:
  y0,y1=sorted((front+sgn*.06,front-sgn*.6))
  g=bmesh.ops.create_cube(bm,size=1)['verts'];bmesh.ops.transform(bm,matrix=Matrix.Translation(((x0+x1)/2,(y0+y1)/2,(clo.z-.1+1.615)/2))@Matrix.Diagonal((x1-x0,y1-y0,1.615-clo.z+.1,1)),verts=g)
 me=bpy.data.meshes.new('V9 | Knee space cutter');bm.to_mesh(me);bm.free();k=bpy.data.objects.new('V9 | Knee space cutter',me);col.objects.link(k);k.hide_render=True;k.display_type='BOUNDS'
 m=cab.modifiers.new('Knee spaces','BOOLEAN');m.operation='DIFFERENCE';m.object=k;m.solver='EXACT';m.use_hole_tolerant=True
print('STRICT2 knee spaces',n,'in',len(cuts),'benches',flush=True)
# 4. R&D: a fourth bench row across the empty entrance half, and the two front rows carried on east of the aisle.
copy_objs(region(83.5,124.5,-102.3,-98.2),Matrix.Translation((0,-8,0)))
for y in (-84,-92):copy_objs(region(83.5,94.5,y-2.3,y+1.8),Matrix.Translation((45,0,0)))
bench=region(114,124.5,-102.3,-98.2)
copy_objs(bench,Matrix.Translation((128,-108.5,0))@Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Translation((-119,100,0)))
copy_objs(bench,Matrix.Translation((20,0,0)))
copy_objs(bench,Matrix.Translation((147,-105.5,0))@Matrix.Rotation(-math.pi/2,4,'Z')@Matrix.Translation((-119,100,0)))
# 5. Tall sample storage along the R&D side walls near the entrance (copies of the QA/QC cabinets, turned to face
# into the room).
proto=[o for o in s.objects if o.name.startswith(('Sample storage','V9 | Sample cabinet')) and not o.hide_render and bbox(o)[0].y>-8 and 93.5<cx(o)<98.5]
plo,phi=union(proto);pc=(plo+phi)/2;n=0
for xw,d,ys in ((75,-1,(-110,-105.5,-101)),(145,1,(-96,-91.5,-87,-82.5))):
 for yc in ys:
  hit=wall_at((xw,yc,2.0),(d,0,0))
  if hit is None:continue
  g=copy_objs(proto,Matrix.Translation(-pc));a=math.atan2(0,-d)-math.atan2(-1,0)
  for k in g:k.matrix_world=Matrix.Rotation(a,4,'Z')@k.matrix_world
  glo,ghi=union(g);back=ghi.x if d>0 else glo.x
  for k in g:k.matrix_world=Matrix.Translation((hit.x-d*.005-back,yc-(glo.y+ghi.y)/2,pc.z))@k.matrix_world;mark(*bbox(k))
  n+=1
print('STRICT2 R&D bench row, east benches and wall storage',n,flush=True)

# J. Landscape beyond the fence: gentle rolling scrubland instead of a flat patchwork of parcels. A 3.2 km terrain mesh
# rises from the fence line into low hills (up to about 25 m, 1.5 km out), the ground shades smoothly between dry grass,
# red-brown soil and olive scrub, and bushes and small trees are scattered over it. The entrance road and the railway
# now run on to the edge of the terrain instead of stopping just outside the fence.
site=bpy.data.objects['V7 | 40 acre trapezium site']
top=[site.matrix_world@v.co for v in site.data.vertices if (site.matrix_world@v.co).z>-.5];sc=sum(top,Vector())/len(top)
POLY=sorted({(round(v.x,2),round(v.y,2)) for v in top},key=lambda p:math.atan2(p[1]-sc.y,p[0]-sc.x))
def inside(x,y):
 ins=False
 for (x1,y1),(x2,y2) in zip(POLY,POLY[1:]+POLY[:1]):
  if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1:ins=not ins
 return ins
def seg_d(x,y,a,b):
 ax,ay=a;bx,by=b;dx,dy=bx-ax,by-ay;t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)));return math.hypot(x-ax-t*dx,y-ay-t*dy)
def d_site(x,y):return 0 if inside(x,y) else min(seg_d(x,y,a,b) for a,b in zip(POLY,POLY[1:]+POLY[:1]))
def sstep(a,b,x):t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
rail=bpy.data.objects['V7 | Railway ballast bed'];rlo,rhi=bbox(rail)
RA,RB=(rlo.x,rlo.y),(rhi.x,rhi.y);U=Vector((RB[0]-RA[0],RB[1]-RA[1],0)).normalized()
def d_corridor(x,y):
 # the railway (on its full, extended line) and the entrance road south of the gate stay level
 dr=abs((x-RA[0])*U.y-(y-RA[1])*U.x);dn=abs(x) if y<-190 else 1e9
 return min(dr-8,dn-9)
from mathutils import noise
CX,CY,HALF=0,110,1600
me=bpy.data.meshes.new('V9 | Surrounding terrain');bm=bmesh.new();bmesh.ops.create_grid(bm,x_segments=320,y_segments=320,size=HALF)
scrub=[]
for v in bm.verts:
 x,y=v.co.x+CX,v.co.y+CY;d=d_site(x,y);dc=d_corridor(x,y)
 m=sstep(25,320,d)*sstep(0,70,dc)*sstep(HALF,HALF-260,max(abs(x-CX),abs(y-CY)))
 h=(noise.fractal(Vector((x/650,y/650,.3)),1.0,2.0,4)+1)/2
 v.co=(x,y,-.03+m*(3+22*sstep(250,1300,d))*h)
 sb=noise.fractal(Vector((x/170,y/170,4.1)),1.0,2.0,3)*1.5+.25
 scrub.append(max(0,min(1,sb))*sstep(14,45,d)*sstep(2,14,dc))
bm.to_mesh(me);bm.free()
for p in me.polygons:p.use_smooth=True
at=me.attributes.new('scrub','FLOAT','POINT');at.data.foreach_set('value',scrub)
terrain=bpy.data.objects.new('V9 | Surrounding terrain',me);s.collection.objects.link(terrain)
# Ground material: smooth regional and patch variation (no hard-edged parcels), fine soil grain, scrub-darkened ground,
# and the same aerial haze with distance as before.
T=bpy.data.materials.new('V9 terrain scrubland');T.use_nodes=True;nt=T.node_tree;TP=nt.nodes['Principled BSDF'];NL=nt.links
geo=nt.nodes.new('ShaderNodeNewGeometry')
def tnoise(scale,detail=5,rough=.55,w=0):
 n=nt.nodes.new('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough;n.inputs['W'].default_value=w
 NL.new(geo.outputs['Position'],n.inputs['Vector']);return n.outputs['Fac']
def tramp(src,stops):
 r=nt.nodes.new('ShaderNodeValToRGB');e=r.color_ramp.elements
 e[0].position,e[0].color=stops[0][0],(*stops[0][1],1);e[1].position,e[1].color=stops[-1][0],(*stops[-1][1],1)
 for p_,c_ in stops[1:-1]:e.new(p_).color=(*c_,1)
 NL.new(src,r.inputs['Fac']);return r.outputs['Color']
def tmix(a,b,f,blend='MIX'):
 mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type=blend
 for i,val in ((6,a),(7,b),(0,f)):
  if isinstance(val,(int,float)):mx.inputs[i].default_value=val
  elif isinstance(val,tuple):mx.inputs[i].default_value=(*val,1)
  else:NL.new(val,mx.inputs[i])
 return mx.outputs[2]
col_=tramp(tnoise(.0015,4,.5,1),[(.3,(.20,.165,.10)),(.45,(.165,.125,.08)),(.6,(.19,.12,.072)),(.75,(.12,.12,.065))])
col_=tmix(col_,tramp(tnoise(.011,5,.55,2),[(.35,(1.05,1.04,1.0)),(.65,(.58,.64,.44))]),1.0,'MULTIPLY')
col_=tmix(col_,tramp(tnoise(.35,3,.6,5),[(.55,(1,1,1)),(.72,(.8,.82,.74))]),1.0,'MULTIPLY')   # grass clumps
attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_name='scrub'
sm=nt.nodes.new('ShaderNodeMath');sm.operation='MULTIPLY';sm.inputs[1].default_value=.6;NL.new(attr.outputs['Fac'],sm.inputs[0])
col_=tmix(col_,(.09,.09,.05),sm.outputs[0])
col_=tmix(col_,tramp(tnoise(1.2,3,.6,3),[(.3,(.8,.8,.8)),(.7,(1.12,1.1,1.06))]),1.0,'MULTIPLY')
col_=tmix(col_,tramp(tnoise(4,2,.6,6),[(.35,(.85,.85,.85)),(.65,(1.08,1.06,1.03))]),1.0,'MULTIPLY')
cam=nt.nodes.new('ShaderNodeCameraData');hz=nt.nodes.new('ShaderNodeMapRange');hz.inputs['From Min'].default_value=1100;hz.inputs['From Max'].default_value=6500;hz.inputs['To Max'].default_value=.42
NL.new(cam.outputs['View Distance'],hz.inputs['Value']);col_=tmix(col_,(.4,.47,.56),hz.outputs[0])
NL.new(col_,TP.inputs['Base Color']);TP.inputs['Roughness'].default_value=.95;TP.inputs['Specular IOR Level'].default_value=.3
bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;NL.new(tnoise(2.5,3,.6,4),bump.inputs['Height']);NL.new(bump.outputs['Normal'],TP.inputs['Normal'])
me.materials.append(T)
far=bpy.data.objects['V9 | Surrounding landscape'];far.data.materials[0]=T;far.location.z-=.005
# Bushes and small trees: a few low-poly shapes, scattered by geometry nodes at the 'scrub' density.
FOL=bpy.data.materials.new('V9 scrub foliage');FOL.use_nodes=True;ft=FOL.node_tree;fb=ft.nodes['Principled BSDF'];FL=ft.links
# Each plant its own green, lit unevenly across the canopy, darker underneath, with a leafy surface.
oi=ft.nodes.new('ShaderNodeObjectInfo');fr=ft.nodes.new('ShaderNodeValToRGB');e=fr.color_ramp.elements;e[0].color=(.028,.036,.014,1);e[1].color=(.085,.08,.036,1);e.new(.5).color=(.05,.058,.022,1)
FL.new(oi.outputs['Random'],fr.inputs['Fac'])
ftc=ft.nodes.new('ShaderNodeTexCoord');fn=ft.nodes.new('ShaderNodeTexNoise');fn.inputs['Scale'].default_value=2.2;fn.inputs['Detail'].default_value=4;FL.new(ftc.outputs['Object'],fn.inputs['Vector'])
fv=ft.nodes.new('ShaderNodeMapRange');fv.inputs['To Min'].default_value=.65;fv.inputs['To Max'].default_value=1.3;FL.new(fn.outputs['Fac'],fv.inputs['Value'])
fz=ft.nodes.new('ShaderNodeSeparateXYZ');FL.new(ftc.outputs['Object'],fz.inputs[0])
fzr=ft.nodes.new('ShaderNodeMapRange');fzr.inputs['From Min'].default_value=0;fzr.inputs['From Max'].default_value=3.5;fzr.inputs['To Min'].default_value=.55;fzr.inputs['To Max'].default_value=1.05;FL.new(fz.outputs['Z'],fzr.inputs['Value'])
fm=ft.nodes.new('ShaderNodeMath');fm.operation='MULTIPLY';FL.new(fv.outputs[0],fm.inputs[0]);FL.new(fzr.outputs[0],fm.inputs[1])
fmix=ft.nodes.new('ShaderNodeMix');fmix.data_type='RGBA';fmix.blend_type='MULTIPLY';fmix.inputs[0].default_value=1;FL.new(fr.outputs['Color'],fmix.inputs[6])
fcol=ft.nodes.new('ShaderNodeCombineColor');FL.new(fm.outputs[0],fcol.inputs[0]);FL.new(fm.outputs[0],fcol.inputs[1]);FL.new(fm.outputs[0],fcol.inputs[2]);FL.new(fcol.outputs[0],fmix.inputs[7])
FL.new(fmix.outputs[2],fb.inputs['Base Color']);fb.inputs['Roughness'].default_value=.8
leaf=ft.nodes.new('ShaderNodeTexNoise');leaf.inputs['Scale'].default_value=9;leaf.inputs['Detail'].default_value=6;FL.new(ftc.outputs['Object'],leaf.inputs['Vector'])
fbump=ft.nodes.new('ShaderNodeBump');fbump.inputs['Strength'].default_value=.85;fbump.inputs['Distance'].default_value=.08;FL.new(leaf.outputs['Fac'],fbump.inputs['Height']);FL.new(fbump.outputs['Normal'],fb.inputs['Normal'])
BARK=bpy.data.materials.new('V9 bark');BARK.diffuse_color=(.07,.055,.04,1);BARK.use_nodes=True;BARK.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.07,.055,.04,1)
shapes=bpy.data.collections.new('V9 | Scrub shapes');s.collection.children.link(shapes);shapes.hide_render=True;shapes.hide_viewport=True
rs=random.Random(11)
def blob(bm,r,c,sz=1):
 # One leafy clump: a noise-dented sphere.
 g=bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r)['verts'];off=Vector((rs.random()*50,rs.random()*50,0))
 for v in g:
  k=1+.3*noise.noise(v.co*(2.6/r)+off);v.co=Vector((v.co.x*k,v.co.y*k,v.co.z*k*sz))+Vector(c)
 for f in {f for v in g for f in v.link_faces}:f.material_index=1
def crown(bm,n,R,H,z0,rmin,rmax):
 # Clumps packed into a flattened dome: the outline of a real crown rather than a single ball.
 for k in range(n):
  a=rs.uniform(0,2*math.pi);d=R*math.sqrt(rs.random());h=z0+H*(1-(d/R)**2)*rs.uniform(.55,1)
  blob(bm,rs.uniform(rmin,rmax),(d*math.cos(a),d*math.sin(a),h),.8)
def limb(bm,a,b,r0,r1):
 a,b=Vector(a),Vector(b);g=bmesh.ops.create_cone(bm,cap_ends=True,segments=7,radius1=r0,radius2=r1,depth=(b-a).length)['verts']
 R=(b-a).to_track_quat('Z','Y').to_matrix().to_4x4();bmesh.ops.transform(bm,matrix=Matrix.Translation((a+b)/2)@R,verts=g)
for i in range(3):
 bm=bmesh.new();crown(bm,6+i,.9,.55,.35,.32,.55)
 me=bpy.data.meshes.new(f'V9 | Bush {i}');bm.to_mesh(me);bm.free();me.materials.append(BARK);me.materials.append(FOL)
 for p in me.polygons:p.use_smooth=True
 shapes.objects.link(bpy.data.objects.new(f'V9 | Bush {i}',me))
for i in range(2):
 bm=bmesh.new();limb(bm,(0,0,-.1),(0,0,2.3),.2,.13)
 for k in range(3):
  a=k*2.1+i;limb(bm,(0,0,2.1),(1.5*math.cos(a),1.5*math.sin(a),3.4),.11,.06)
 crown(bm,14,2.9,1.1,3.2+i*.4,.75,1.25)
 me=bpy.data.meshes.new(f'V9 | Field tree {i}');bm.to_mesh(me);bm.free();me.materials.append(BARK);me.materials.append(FOL)
 for p in me.polygons:p.use_smooth=True
 shapes.objects.link(bpy.data.objects.new(f'V9 | Field tree {i}',me))
ng=bpy.data.node_groups.new('V9 scrub scatter','GeometryNodeTree')
ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
N,GL=ng.nodes,ng.links
def sk(socks,name):return next(k for k in socks if k.name==name and k.enabled)
gi=N.new('NodeGroupInput');go=N.new('NodeGroupOutput')
na=N.new('GeometryNodeInputNamedAttribute');na.data_type='FLOAT';na.inputs['Name'].default_value='scrub'
mul=N.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.0065;GL.new(na.outputs['Attribute'],mul.inputs[0])
dist=N.new('GeometryNodeDistributePointsOnFaces');dist.distribute_method='RANDOM';GL.new(gi.outputs[0],dist.inputs['Mesh']);GL.new(mul.outputs[0],dist.inputs['Density']);dist.inputs['Seed'].default_value=5
ci=N.new('GeometryNodeCollectionInfo');ci.inputs['Collection'].default_value=shapes;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
iop=N.new('GeometryNodeInstanceOnPoints');GL.new(dist.outputs['Points'],iop.inputs['Points']);GL.new(ci.outputs[0],iop.inputs['Instance']);iop.inputs['Pick Instance'].default_value=True
ri=N.new('FunctionNodeRandomValue');ri.data_type='INT';sk(ri.inputs,'Min').default_value=0;sk(ri.inputs,'Max').default_value=5;ri.inputs['Seed'].default_value=2;GL.new(sk(ri.outputs,'Value'),iop.inputs['Instance Index'])
rr=N.new('FunctionNodeRandomValue');rr.data_type='FLOAT_VECTOR';sk(rr.inputs,'Min').default_value=(0,0,0);sk(rr.inputs,'Max').default_value=(0,0,6.283);rr.inputs['Seed'].default_value=3;GL.new(sk(rr.outputs,'Value'),iop.inputs['Rotation'])
rsc=N.new('FunctionNodeRandomValue');rsc.data_type='FLOAT';sk(rsc.inputs,'Min').default_value=.7;sk(rsc.inputs,'Max').default_value=1.9;rsc.inputs['Seed'].default_value=4;GL.new(sk(rsc.outputs,'Value'),iop.inputs['Scale'])
j=N.new('GeometryNodeJoinGeometry');GL.new(gi.outputs[0],j.inputs[0]);GL.new(iop.outputs[0],j.inputs[0]);GL.new(j.outputs[0],go.inputs[0])
terrain.modifiers.new('Scrub','NODES').node_group=ng
mark(Vector((CX-HALF,CY-HALF,-1)),Vector((CX+HALF,CY+HALF,40)))
# The entrance road runs on south to the edge of the terrain, and the railway on in both directions.
road=bpy.data.objects['V7 | Asphalt road 04'];alo,ahi=bbox(road)
box('V9 | Approach road',(alo.x,CY-HALF-50,ahi.z-.15),(ahi.x,alo.y+.05,ahi.z-.002),road.data.materials[0])
dash=box('V9 | Approach road centre line',(-.075,alo.y-3.5,ahi.z-.001),(.075,alo.y-.5,ahi.z+.001),bpy.data.materials['V3 | V7 road paint'])
ar=dash.modifiers.new('Dashes','ARRAY');ar.count=int((alo.y-(CY-HALF))/9);ar.use_relative_offset=False;ar.use_constant_offset=True;ar.constant_offset_displace=(0,-9,0)
for o in [o for o in s.objects if o.name.startswith(('V7 | Railway ballast bed','V7 | Railway rail')) and not o.hide_render]:
 W=o.matrix_world;Wi=W.inverted();mid=Vector(((RA[0]+RB[0])/2,(RA[1]+RB[1])/2,0))
 for v in o.data.vertices:
  p=W@v.co;t=(p-mid).xy.dot(U.xy);v.co=Wi@(p+U*(2100 if t>0 else -2100))
print('STRICT2 terrain',len(terrain.data.vertices),'vertices over',tuple(round(v) for v in (*bbox(terrain)[0].xy,*bbox(terrain)[1].xy)),'; road and railway run on',flush=True)

# Windows: the glazing's 0.13 transmission roughness turned the view out into fog.
for m in [m for m in bpy.data.materials if m.name.startswith('V5 | Neutral solar control glazing') and m.use_nodes]:
 for nd in m.node_tree.nodes:
  if nd.type=='MAP_RANGE':nd.inputs['To Min'].default_value,nd.inputs['To Max'].default_value=.0,.025
print('STRICT2 window glazing clear',flush=True)

s['v9_strict2_regions']=json.dumps(regions);s['v9_strict2_fixed']=True
