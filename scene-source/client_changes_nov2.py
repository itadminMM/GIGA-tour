"""Client change list of 2 November 2026, applied after strict_review_fixes_3.py.

The client sent videos of their own laboratory equipment and asked for:
O. R&D
   - the instruments in the videos (overhead stirrers on cast-iron horseshoe stands, digital hotplate stirrers,
     halogen moisture analysers, a separating-funnel rack);
   - researchers' PC workstations on some benches (the large bench display goes);
   - bigger machinery and composition screens along the back wall;
   - black granite worktops, glassware and blue crates, as in their lab.
P. QA/QC: an ICP-OES station with autosampler, exhaust duct, argon cylinders and its PC, the other key analysers
   (UV-Vis, XRF, moisture, muffle furnace, drying oven, digestion block), proper PCs, a sample store and two lab
   refrigerators, black benches over blue cabinets.
Q. Mechanical: black mass bulk bags in place of the drums and IBC tank; the shredders' white front hatch and
   control panel (which sank into the skid) restyled and stood on the floor.
R. Chemical: the FP-301/302 filter presses at pilot size, on the scale of the drums beside them.
S. Warehouse: more bulk bags in place of carton loads in view, a forklift carrying a bag that moves through the
   camera pan, and a second forklift parked in the background.

Screen and poster images come from make_screen_textures.py (scene-source/textures/) and are packed into the file.
Changed regions go to the scene's 'v9_nov2_regions' for changed_frames.py --key v9_nov2_regions.
"""
import bpy,bmesh,math,json,re,random
from pathlib import Path
from mathutils import Vector,Matrix

s=bpy.context.scene
if s.get('v9_nov2_fixed'):raise RuntimeError('client_changes_nov2.py has already been applied to this file')
for l in s.view_layers:l.use='Complete' in l.name
VL=next(l for l in s.view_layers if l.use)
TEX=Path(__file__).resolve().parent/'textures'
rnd=random.Random(1102)
regions=[]
def bbox(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box];return Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)])
def mark(lo,hi):regions.append([round(v,3) for v in (*lo,*hi)])
def hide(o):mark(*bbox(o));o.hide_render=True;o.hide_viewport=True
def ray(p,d,dist=40):
 dg=VL.depsgraph;p=Vector(p);d=Vector(d).normalized()
 for _ in range(20):
  ok,loc,n,i,ob,m=s.ray_cast(dg,p,d,distance=dist)
  if not ok:return None,None
  oo=ob.original
  if not oo.hide_render and not oo.name.startswith('V9 | Nov2'):return loc,oo
  p=loc+d*.0005
 return None,None
col=bpy.data.collections.new('V9 | Client changes 2 Nov');s.collection.children.link(col)

# Materials.
def mat(name,rgb,rough=.5,metal=0.,emit=None,strength=0.,trans=0.,ior=1.45,image=None,alpha=1.):
 m=bpy.data.materials.new('V9 | Nov2 '+name);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF']
 b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 b.inputs['Transmission Weight'].default_value=trans;b.inputs['IOR'].default_value=ior;m.diffuse_color=(*rgb,1)
 if image:
  im=bpy.data.images.load(str(TEX/image),check_existing=True);im.pack();tx=t.nodes.new('ShaderNodeTexImage');tx.image=im
  t.links.new(tx.outputs['Color'],b.inputs['Base Color']);t.links.new(tx.outputs['Color'],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=strength
 elif emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=strength
 if alpha<1:b.inputs['Alpha'].default_value=alpha
 return m
WHITE=mat('instrument white',(.78,.78,.75),.45);GREYW=mat('warm grey plastic',(.55,.55,.52),.5);DARK=mat('charcoal plastic',(.035,.037,.04),.45)
CAST=mat('cast iron',(.045,.045,.05),.62,.2);CHROME=mat('chrome',(.8,.8,.82),.12,1.);STEEL=mat('stainless',(.6,.6,.62),.3,1.)
GLASS=mat('borosilicate glass',(.95,.97,.98),.02,0,trans=1.,ior=1.47);SLURRY=mat('black mass slurry',(.03,.03,.032),.25,trans=.0)
LIQ_B=mat('blue leach liquor',(.25,.5,.75),.05,trans=.85,ior=1.34);LIQ_G=mat('green nickel liquor',(.35,.7,.4),.05,trans=.85,ior=1.34);LIQ_P=mat('pink cobalt liquor',(.8,.35,.45),.05,trans=.85,ior=1.34)
PTFE=mat('blue PTFE',(.08,.28,.7),.4);WOOD=mat('lab rack timber',(.22,.11,.05),.55);LED_R=mat('red LED',(1,.1,.05),.3,emit=(1,.08,.03),strength=6.)
LCD=mat('LCD grey-green',(.32,.38,.32),.35,emit=(.4,.48,.4),strength=.4);YEL=mat('warning yellow',(.95,.75,.05),.4);RED=mat('label red',(.7,.06,.05),.45)
BLUECAB=mat('blue cabinet',(.04,.12,.38),.4);GREYP=mat('grey powder coat',(.42,.44,.46),.5);CRATE=mat('blue crate',(.03,.2,.62),.45);RUBBER=mat('black hose',(.02,.02,.02),.6)
GRAN=bpy.data.materials.new('V9 | Nov2 black granite');GRAN.use_nodes=True
gt=GRAN.node_tree;gb=gt.nodes['Principled BSDF'];gb.inputs['Roughness'].default_value=.22
gn=gt.nodes.new('ShaderNodeTexVoronoi');gn.inputs['Scale'].default_value=180;gr=gt.nodes.new('ShaderNodeValToRGB');e=gr.color_ramp.elements;e[0].position,e[0].color=.05,(.11,.11,.115,1);e[1].position,e[1].color=.12,(.012,.012,.014,1)
gt.links.new(gn.outputs['Distance'],gr.inputs['Fac']);gt.links.new(gr.outputs['Color'],gb.inputs['Base Color']);GRAN.diffuse_color=(.02,.02,.022,1)

# Builder: one object per model, several materials, local origin at the model's footprint centre on its support,
# front facing -y.
class B:
 def __init__(s_):s_.bm=bmesh.new();s_.mats=[]
 def _tag(s_,vs,m,smooth=False):
  if m not in s_.mats:s_.mats.append(m)
  i=s_.mats.index(m)
  for f in {f for v in vs for f in v.link_faces}:f.material_index=i;f.smooth=smooth
  return vs
 def box(s_,lo,hi,m,bev=0.):
  lo,hi=Vector(lo),Vector(hi);vs=bmesh.ops.create_cube(s_.bm,size=1)['verts']
  bmesh.ops.transform(s_.bm,matrix=Matrix.Translation((lo+hi)/2)@Matrix.Diagonal((*(hi-lo),1)),verts=vs)
  if bev:
   es=[e for e in s_.bm.edges if e.verts[0] in vs and e.verts[1] in vs];r=bmesh.ops.bevel(s_.bm,geom=es,offset=min(bev,min(hi-lo)/2.2),segments=2,affect='EDGES',profile=.5)
   vs=[v for v in vs if v.is_valid]+list(r['verts'])
  return s_._tag(vs,m)
 def cyl(s_,c,r,h,m,axis='Z',seg=24,r2=None,smooth=True):
  vs=bmesh.ops.create_cone(s_.bm,cap_ends=True,segments=seg,radius1=r,radius2=r if r2 is None else r2,depth=h)['verts']
  R={'Z':Matrix(),'X':Matrix.Rotation(math.pi/2,4,'Y'),'Y':Matrix.Rotation(math.pi/2,4,'X')}[axis]
  bmesh.ops.transform(s_.bm,matrix=Matrix.Translation(c)@R,verts=vs);return s_._tag(vs,m,smooth)
 def sphere(s_,c,r,m,sz=(1,1,1),seg=20):
  vs=bmesh.ops.create_uvsphere(s_.bm,u_segments=seg,v_segments=seg//2,radius=r)['verts']
  bmesh.ops.transform(s_.bm,matrix=Matrix.Translation(c)@Matrix.Diagonal((*sz,1)),verts=vs);return s_._tag(vs,m,True)
 def rod(s_,a,b,r,m,seg=10):
  a,b=Vector(a),Vector(b);vs=bmesh.ops.create_cone(s_.bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=(b-a).length)['verts']
  bmesh.ops.transform(s_.bm,matrix=Matrix.Translation((a+b)/2)@(b-a).to_track_quat('Z','Y').to_matrix().to_4x4(),verts=vs);return s_._tag(vs,m,True)
 def screen(s_,x0,x1,z0,z1,y,m):
  # a picture quad facing -y with its image the right way round
  uv=s_.bm.loops.layers.uv.verify();vs=[s_.bm.verts.new(c) for c in ((x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1))];f=s_.bm.faces.new(vs)
  for l,c in zip(f.loops,((0,0),(1,0),(1,1),(0,1))):l[uv].uv=c
  return s_._tag(vs,m)
 def done(s_,name,M):
  me=bpy.data.meshes.new(name);s_.bm.to_mesh(me);s_.bm.free()
  for m in s_.mats:me.materials.append(m)
  o=bpy.data.objects.new(name,me);col.objects.link(o);o.matrix_world=M;lo,hi=bbox(o);mark(lo,hi);ITEMS.append((o,lo,hi));return o
def place(x,y,z,rot=0.):return Matrix.Translation((x,y,z))@Matrix.Rotation(rot,4,'Z')

# Model library (dimensions from the client's videos and typical catalogue sizes).
def beaker(b,c,r=.055,h=.14,liq=None,fill=.6):
 x,y,z=c;b.cyl((x,y,z+h/2),r,h,GLASS,seg=28)
 if liq:b.cyl((x,y,z+.004+h*fill/2),r*.94,h*fill,liq,seg=28)
def overhead_stirrer(name,M,liq=SLURRY):
 b=B()
 # cast-iron horseshoe base, open to the front
 b.box((-.15,-.12,0),(-.08,.17,.03),CAST,.008);b.box((.08,-.12,0),(.15,.17,.03),CAST,.008);b.box((-.15,.1,0),(.15,.19,.034),CAST,.008)
 for sx in(-1,1):b.cyl((sx*.115,-.115,.006),.022,.012,DARK)
 b.cyl((0,.145,.034+.45),.0125,.9,CHROME)
 b.box((-.025,.12,.6),(.025,.17,.65),CAST,.004);b.rod((0,.145,.625),(0,.03,.625),.008,CHROME)
 # motor head: dark body, white control face with a red LED readout, knob and switch; chuck and stirring shaft
 b.box((-.065,-.11,.52),(.065,.13,.73),DARK,.012);b.box((-.06,-.118,.53),(.06,-.105,.72),WHITE,.004)
 b.box((-.045,-.122,.66),(.045,-.117,.695),LED_R);b.cyl((.025,-.125,.6),.015,.02,DARK,axis='Y');b.box((-.04,-.122,.58),(-.015,-.117,.61),RED)
 for k in range(5):b.box((-.05+k*.022,-.06,.731),(-.042+k*.022,.1,.733),CAST)
 b.cyl((0,-.02,.495),.02,.05,CHROME);b.rod((0,-.02,.47),(0,-.02,.07),.004,CHROME);b.box((-.025,-.024,.06),(.025,-.016,.075),PTFE)
 beaker(b,(0,-.02,0),.065,.18,liq,.55);return b.done(name,M)
def hotplate_stirrer(name,M,vessel='beaker',liq=LIQ_B):
 b=B()
 b.box((-.105,-.17,0),(.105,.15,.075),WHITE,.025);b.box((-.1,-.178,.012),(.1,-.16,.07),GREYW,.006)
 for sx in(-1,1):b.cyl((sx*.045,-.188,.04),.019,.022,DARK,axis='Y');b.box((sx*.045-.03,-.181,.055),(sx*.045-.012,-.178,.066),DARK)
 b.box((-.098,-.181,.02),(-.085,-.178,.032),RED)
 b.box((-.092,-.075,.078),(.092,.13,.092),WHITE,.006)
 for sx in(-1,1):b.box((sx*.07-.012,-.08,.072),(sx*.07+.012,-.072,.094),CHROME)
 b.box((-.09,.15,.03),(.09,.175,.05),WHITE,.008)
 if vessel=='beaker':beaker(b,(0,.027,.093),.05,.12,liq,.5)
 elif vessel=='flask':
  b.cyl((0,.027,.093+.06),.065,.12,GLASS,seg=28,r2=.02);b.cyl((0,.027,.093+.16),.018,.08,GLASS);b.cyl((0,.027,.093+.032),.06,.055,liq,seg=28,r2=.04)
 return b.done(name,M)
def moisture_analyser(name,M):
 b=B()
 b.box((-.11,-.19,0),(.11,.17,.085),WHITE,.02)
 b.box((-.07,-.196,.045),(.07,-.188,.075),LCD);b.box((-.1,-.195,.01),(.1,-.188,.042),GREYW,.004)
 for k,c in enumerate((GREYW,YEL,RED,GREYW)):b.cyl((-.06+k*.04,-.197,.026),.007,.008,c,axis='Y')
 b.box((-.11,-.03,.085),(.11,.19,.22),WHITE,.03);b.box((-.075,-.036,.11),(.075,-.028,.185),DARK)
 b.box((-.06,.02,.221),(.06,.15,.226),DARK)
 for k in range(7):b.box((-.055,.03+k*.017,.226),(.055,.036+k*.017,.229),CAST)
 b.box((.02,-.037,.115),(.04,-.034,.135),YEL);return b.done(name,M)
def funnel_rack(name,M,n=5):
 b=B();L=.18*n+.2
 b.box((-L/2,-.11,0),(L/2,.11,.03),WOOD,.006);b.box((-L/2,-.06,.43),(L/2,.06,.45),WOOD,.004)
 for sx in(-1,1):b.cyl((sx*(L/2-.05),0,.03+.31),.022,.62,WOOD)
 b.rod((-L/2+.05,.03,.28),(L/2-.05,.03,.28),.008,DARK)
 for k in range(n):
  x=-L/2+.2+k*.18;b.sphere((x,0,.53),.06,GLASS,(1,1,1.25));b.cyl((x,0,.62),.012,.05,GLASS);b.cyl((x,0,.65),.015,.02,PTFE)
  b.cyl((x,0,.405),.04,.08,GLASS,r2=.006);b.box((x-.02,-.007,.33),(x+.02,.007,.345),PTFE);b.cyl((x,0,.3),.004,.1,GLASS)
  b.cyl((x,0,.5),.055,.05,LIQ_G if k%2 else LIQ_P,seg=20)
 return b.done(name,M)
def bottle(b,c,r,h,m,cap=DARK):
 x,y,z=c;b.cyl((x,y,z+h*.4),r,h*.8,m,seg=18);b.cyl((x,y,z+h*.86),r*.45,h*.12,m,seg=14);b.cyl((x,y,z+h*.96),r*.5,h*.08,cap,seg=14)
AMBER=mat('amber glass',(.35,.15,.03),.08,trans=.6,ior=1.5);HDPE=mat('HDPE white',(.86,.86,.84),.5);ORANGE=mat('orange cap',(.95,.35,.05),.45)
def glassware(name,M):
 b=B()
 beaker(b,(-.18,0,0),.045,.11,LIQ_B,.5);beaker(b,(-.07,.05,0),.035,.08)
 b.cyl((.04,0,.06),.055,.12,GLASS,seg=24,r2=.016);b.cyl((.04,0,.14),.014,.06,GLASS);b.cyl((.04,0,.035),.048,.06,LIQ_P,seg=24,r2=.03)
 bottle(b,(.17,.04,0),.04,.2,AMBER);bottle(b,(.26,-.02,0),.035,.18,GLASS,PTFE)
 b.cyl((-.3,.05,.09),.035,.18,HDPE,seg=16);b.rod((-.3,.05,.18),(-.36,.02,.22),.004,HDPE)
 return b.done(name,M)
def tube_rack(name,M,cap=ORANGE,rackm=WOOD,n=6):
 b=B();W=n*.03+.03
 b.box((-W/2,-.04,0),(W/2,.04,.012),rackm,.003);b.box((-W/2,-.04,.07),(W/2,.04,.08),rackm,.003)
 for sx in(-1,1):b.box((sx*W/2-.008,-.04,0),(sx*W/2,.04,.08),rackm)
 for k in range(n):
  x=-W/2+.03+k*.03;b.cyl((x,0,.07),.008,.12,GLASS,seg=12);b.cyl((x,0,.135),.009,.015,cap,seg=12)
 return b.done(name,M)
def crate(name,M):
 # open-top plastic crate: walls with a rolled rim and ribs, hand holes in the ends, bagged samples inside
 b=B()
 for lo,hi in(((-.3,-.2,0),(.3,-.18,.32)),((-.3,.18,0),(.3,.2,.32)),((-.3,-.2,0),(-.28,.2,.32)),((.28,-.2,0),(.3,.2,.32)),((-.3,-.2,0),(.3,.2,.02))):b.box(lo,hi,CRATE,.005)
 for z in(.1,.2,.3):b.box((-.305,-.205,z),(.305,.205,z+.015),CRATE,.004)
 for sx in(-1,1):b.box((sx*.3-.006,-.06,.24),(sx*.3+.006,.06,.28),DARK,.01)
 b.box((-.25,-.15,.02),(.05,.15,.22),HDPE,.04);b.box((.07,-.14,.02),(.25,.12,.18),mat('sample bag',(.75,.75,.72),.35,trans=.3),.03);return b.done(name,M)
def monitor(name,M,screen):
 b=B()
 b.box((-.17,-.08,0),(.17,.08,.012),DARK,.004);b.box((-.025,.01,.012),(.025,.04,.2),DARK,.006)
 b.box((-.29,-.015,.13),(.29,.015,.48),DARK,.006)
 b.screen(-.278,.278,.142,.468,-.0158,screen);return b.done(name,M)
def pc_tower(name,M):
 b=B();b.box((-.095,-.21,0),(.095,.21,.42),DARK,.008);b.box((-.08,-.216,.05),(.08,-.21,.38),GREYW,.004)
 b.cyl((0,-.218,.34),.008,.006,mat('power LED',(.2,.6,1),.3,emit=(.2,.6,1),strength=8.),axis='Y');return b.done(name,M)
def keyboard(name,M):
 b=B();b.box((-.22,-.07,0),(.22,.07,.022),DARK,.006)
 for i in range(5):
  for j in range(16):b.box((-.205+j*.026,-.058+i*.024,.022),(-.185+j*.026,-.04+i*.024,.028),CAST)
 b.box((.27,-.03,0),(.33,.03,.03),DARK,.012);return b.done(name,M)
def paperwork(name,M):
 b=B();PAP=mat('paper',(.88,.88,.85),.7)
 b.box((-.11,-.15,0),(.11,.15,.012),PAP);b.box((.15,-.12,0),(.33,.12,.018),mat('notebook cover',(.05,.15,.35),.5),.003)
 b.cyl((-.2,.05,.05),.04,.1,mat('mug',(.85,.85,.8),.35),seg=20);b.rod((.15,-.15,.004),(.3,-.13,.004),.004,DARK);return b.done(name,M)
SCREENS={k:mat('screen '+k,(1,1,1),.25,image=f'pc_{k}.png',strength=.45) for k in ('lims','icp','uvvis','trials')}
def pc_set(prefix,x,y,top,rot,screen,tower=True):
 R=Matrix.Rotation(rot,4,"Z");at=lambda dx,dy,dz=0:Matrix.Translation((x,y,top))@R@Matrix.Translation((dx,dy,dz))
 # the user sits at -y (local); monitor at the back of the worktop
 monitor(prefix+' monitor',at(0,.32,.001),SCREENS[screen]);keyboard(prefix+' keyboard',at(0,-.02,.001))
 paperwork(prefix+' papers',at(-.62,.05,.001))   # clear of the keyboard
 if tower:pc_tower(prefix+' PC',at(.52,.18,.001))

# Bench surfaces and free space on them. ITEMS caches the boxes of everything in the labs (new models are added as
# they are built), so finding space does not rescan the whole scene.
def surfaces(lab):
 x0,x1,y0,y1=lab
 return [o for o in s.objects if o.name.startswith('Laboratory work surface') and not o.hide_render and o.type=='MESH' and x0<(bbox(o)[0].x+bbox(o)[1].x)/2<x1 and y0<(bbox(o)[0].y+bbox(o)[1].y)/2<y1]
def free_slots(sf,width,margin=.12):
 # gaps along a bench top long enough for an item set, as (x_start, x_end); the top is clear of instruments there
 lo,hi=bbox(sf);occ=[]
 for o,a,b in ITEMS:
  if o.hide_render or o is sf or o.name.startswith(('Laboratory','V9 | Laboratory sink cutout','V9 | Knee space')):continue
  if b.x<lo.x or a.x>hi.x or b.y<lo.y or a.y>hi.y or a.z>hi.z+.9 or b.z<hi.z+.005:continue
  occ.append((a.x-margin,b.x+margin))
 occ.sort();gaps=[];cur=lo.x+.05
 for a,b in occ:
  if a-cur>=width:gaps.append((cur,a))
  cur=max(cur,b)
 if hi.x-.05-cur>=width:gaps.append((cur,hi.x-.05))
 return gaps
def take(sf,width,prefer=None):
 g=free_slots(sf,width)
 if not g:return None
 a,b=min(g,key=lambda g:abs((g[0]+g[1])/2-prefer)) if prefer is not None else g[0]
 c=(a+b)/2 if prefer is None else min(max(prefer,a+width/2),b-width/2)
 return c
RD=(68,152,-116,-74);QA=(90.5,129.5,-46,-4)
ITEMS=[]
for o in s.objects:
 if o.type in('MESH','CURVE','FONT') and not o.hide_render:
  lo,hi=bbox(o);c=(lo+hi)/2
  if any(x0<c.x<x1 and y0<c.y<y1 and c.z<4 for x0,x1,y0,y1 in (RD,QA)):ITEMS.append((o,lo,hi))

# O. R&D
# Black granite worktops (the work-surface mesh is shared by every lab bench).
ws=next(o for o in s.objects if o.name=='Laboratory work surface');ws.data.materials[0]=GRAN
for o in surfaces(RD)+surfaces(QA):mark(*bbox(o))
# The large bench display goes; a PC workstation takes its place.
for o in [o for o in s.objects if o.name.startswith(('LCD bezel','LCD luminous surface','Lab display support','V6 | readable process interface','V6 | live trend cursor')) and not o.hide_render]:
 c=(bbox(o)[0]+bbox(o)[1])/2
 if RD[0]<c.x<RD[1] and RD[2]<c.y<RD[3] and c.z<3:hide(o)
rd=sorted([o for o in surfaces(RD) if bbox(o)[1].x-bbox(o)[0].x>bbox(o)[1].y-bbox(o)[0].y],key=lambda o:(round((bbox(o)[0].y+bbox(o)[1].y)/2),bbox(o)[0].x))
def front_rot(sf):
 # the side the stools are on is the user's side; local -y points to it
 lo,hi=bbox(sf);c=(lo+hi)/2
 st=[o for o in s.objects if o.name.startswith('V9 | Lab stool') and not o.hide_render and lo.x<o.matrix_world.translation.x<hi.x and abs(o.matrix_world.translation.y-c.y)<2]
 side=-1 if not st or st[0].matrix_world.translation.y<c.y else 1
 return (0 if side<0 else math.pi),side
n_pc=n_inst=0;screens=['trials','lims','trials','uvvis']
for i,sf in enumerate(rd):
 lo,hi=bbox(sf);top=hi.z;cy=(lo.y+hi.y)/2;rot,side=front_rot(sf)
 if i%2==0:
  x=take(sf,1.5,prefer=lo.x+1.0 if i%4==0 else hi.x-1.0)
  if x is not None:pc_set(f'V9 | Nov2 R&D workstation {i}',x,cy+side*.05,top,rot,screens[i%4]);n_pc+=1
 # the client's instruments, spread over the benches
 kit=[('stir',.42),('hot',.3),('hot',.3),('glass',.75)] if i%3==0 else [('moist',.32),('hot',.3),('rack',.3),('glass',.75)] if i%3==1 else [('stir',.42),('moist',.32),('hot',.3),('rack',.3)]
 for k,(what,w) in enumerate(kit):
  x=take(sf,w,prefer=lo.x+1.5+k*2.0)
  if x is None:continue
  M=place(x,cy+side*.02,top+.001,rot+rnd.uniform(-.08,.08));nm=f'V9 | Nov2 R&D {what} {i}-{k}'
  if what=='stir':overhead_stirrer(nm,M)
  elif what=='hot':hotplate_stirrer(nm,M,rnd.choice(('beaker','flask')),rnd.choice((LIQ_B,LIQ_G,LIQ_P)))
  elif what=='moist':moisture_analyser(nm,M)
  elif what=='rack':tube_rack(nm,M)
  else:glassware(nm,M)
  n_inst+=1
 # blue crates on the floor at the bench end, as under the client's benches
 if i%2:crate(f'V9 | Nov2 R&D crate {i}',place(hi.x+.45,cy,.96,rnd.uniform(-.1,.1)+math.pi/2))
print('NOV2 R&D workstations',n_pc,'instruments',n_inst,flush=True)

# Bigger machinery along the back wall: two pilot leach reactor rigs (jacketed glass vessels on steel frames with
# their circulators), a rotary evaporator on a cart, and three large screens showing the composition data.
def reactor_rig(name,M,r=.24,h=.55):
 b=B();W,D,H=.6,.4,2.3
 for sx in(-1,1):
  for sy in(-1,1):b.box((sx*W-.02,sy*D-.02,.06),(sx*W+.02,sy*D+.02,H),STEEL);b.cyl((sx*W,sy*D,.03),.03,.06,DARK,axis='X')
 for z in(.1,.9,H-.04):
  for sy in(-1,1):b.box((-W,sy*D-.02,z),(W,sy*D+.02,z+.04),STEEL)
  for sx in(-1,1):b.box((sx*W-.02,-D,z),(sx*W+.02,D,z+.04),STEEL)
 b.box((-W,-.03,1.62),(W,.03,1.66),STEEL);b.box((-W,.15,H-.3),(W,.21,H-.26),STEEL)
 z0=1.0;b.cyl((0,0,z0+h/2),r,h,GLASS,seg=32);b.cyl((0,0,z0+.03+h*.32),r*.82,h*.6,SLURRY,seg=32);b.cyl((0,0,z0-.08),r,.16,GLASS,seg=32,r2=.05)
 b.cyl((0,0,z0-.2),.04,.08,PTFE);b.rod((0,0,z0-.24),(0,-.15,.42),.012,PTFE)
 b.cyl((0,-.15,.2),.13,.4,HDPE,seg=20)
 b.cyl((0,0,z0+h+.02),r+.03,.05,STEEL,seg=32);b.cyl((0,0,z0+h+.06),.09,.04,STEEL)
 b.cyl((0,.03,H-.18),.075,.26,DARK);b.box((-.1,-.07,H-.32),(.1,.12,H-.28),STEEL);b.rod((0,0,H-.32),(0,0,z0+.15),.008,CHROME)
 b.cyl((.15,.05,z0+h+.32),.045,.5,GLASS);b.rod((.15,.05,z0+h+.07),(.15,.05,z0+h+.6),.025,LIQ_B);b.cyl((-.13,.08,z0+h+.12),.025,.12,GLASS)
 b.rod((-r,0,z0+.12),(-W-.25,0,.75),.016,RUBBER);b.rod((-r,0,z0+h-.08),(-W-.35,.05,.75),.016,RUBBER)
 b.box((-W-.55,-.25,0),(-W-.1,.25,.7),WHITE,.02);b.box((-W-.5,-.256,.5),(-W-.15,-.25,.62),LCD)
 b.box((W-.05,-D-.02,1.2),(W+.15,-D+.06,1.5),WHITE,.01);b.box((W-.03,-D-.025,1.33),(W+.13,-D-.02,1.45),LCD)
 return b.done(name,M)
def rotavap_cart(name,M):
 b=B()
 for sx in(-1,1):
  for sy in(-1,1):b.box((sx*.43-.015,sy*.28-.015,.06),(sx*.43+.015,sy*.28+.015,.85),STEEL);b.cyl((sx*.43,sy*.28,.03),.03,.06,DARK,axis='X')
 b.box((-.45,-.3,.82),(.45,.3,.85),STEEL);b.box((-.45,-.3,.2),(.45,.3,.23),STEEL);b.box((-.3,-.2,.23),(.1,.2,.5),DARK,.02)
 z=.85;b.box((-.05,-.05,z),(.4,.25,z+.12),WHITE,.02);b.cyl((-.2,-.08,z+.07),.14,.14,STEEL,seg=28);b.cyl((-.2,-.08,z+.13),.13,.02,LIQ_B,seg=28)
 b.box((.25,.12,z+.12),(.32,.2,z+.7),WHITE,.01);b.box((.0,.05,z+.42),(.3,.22,z+.55),WHITE,.02);b.rod((.05,.1,z+.48),(-.17,-.06,z+.24),.015,GLASS)
 b.sphere((-.2,-.08,z+.2),.09,GLASS);b.sphere((-.2,-.08,z+.17),.07,LIQ_G,(1,1,.5))
 b.cyl((.18,.0,z+.85),.05,.45,GLASS);b.cyl((.18,.0,z+1.09),.02,.04,DARK);b.sphere((.18,-.02,z+.52),.07,GLASS)
 return b.done(name,M)
WALL=mat('display',(1,1,1),.2,image='rd_wall_assay.png',strength=2.2)
def wall_screen(name,M,image):
 b=B();b.box((-1.12,-.06,-.645),(1.12,0,.645),DARK,.008);b.screen(-1.09,1.09,-.615,.615,-.0605,mat('display '+image,(1,1,1),.2,image=image,strength=2.2));return b.done(name,M)
wall,_=ray((115,-78,2.5),(0,1,0));wy=wall.y
for x,img in((102.1,'rd_wall_assay.png'),(113.7,'rd_wall_spectrum.png'),(119.5,'rd_wall_massbalance.png')):wall_screen('V9 | Nov2 R&D composition screen',place(x,wy-.002,2.0+.645),img)
reactor_rig('V9 | Nov2 R&D pilot leach reactor',place(98.6,wy-.5,.96))
reactor_rig('V9 | Nov2 R&D pilot leach reactor',place(106.3,wy-.5,.96),r=.19,h=.45)
rotavap_cart('V9 | Nov2 R&D rotary evaporator',place(116.6,wy-.55,.96))
reactor_rig('V9 | Nov2 R&D pilot leach reactor',place(123.6,wy-.5,.96),r=.2,h=.5)
def glovebox(name,M):
 # inert-atmosphere glovebox for cell work: stainless box with a sloped window and glove ports, antechamber, stand
 b=B()
 for sx in(-1,1):
  for sy in(-1,1):b.box((sx*.72-.025,sy*.36-.025,0),(sx*.72+.025,sy*.36+.025,.8),STEEL)
 b.box((-.75,-.4,.8),(.75,.4,1.62),STEEL,.02);b.box((-.68,-.42,.95),(.68,-.38,1.5),GLASS)
 for k in range(4):b.cyl((-.48+k*.32,-.43,1.1),.075,.03,DARK,axis='Y');b.sphere((-.48+k*.32,-.5,1.0),.07,DARK,(1,1.6,1))
 b.cyl((.98,0,1.2),.2,.45,STEEL,axis='X');b.cyl((1.21,0,1.2),.22,.03,STEEL,axis='X')
 b.box((-.6,-.1,1.62),(-.2,.3,1.9),GREYP,.02);b.box((.3,-.415,1.52),(.6,-.4,1.6),LCD)
 return b.done(name,M)
def mixer_settler(name,M,n=4):
 # bench-scale solvent-extraction train: mixer boxes with stirrer motors feeding clear settlers, on a steel frame
 b=B();L=n*.62
 for sx in(-1,1):
  for sy in(-1,1):b.box((sx*L/2-.02,sy*.3-.02,0),(sx*L/2+.02,sy*.3+.02,.75),STEEL)
 b.box((-L/2,-.3,.72),(L/2,.3,.76),STEEL)
 for k in range(n):
  x=-L/2+.31+k*.62;b.box((x-.28,-.2,.76),(x-.08,.2,.98),GLASS);b.box((x-.27,-.19,.77),(x-.09,.19,.92),(LIQ_B,LIQ_G,LIQ_P,LIQ_B)[k%4])
  b.box((x-.06,-.2,.76),(x+.28,.2,.92),GLASS);b.box((x-.05,-.19,.77),(x+.27,.19,.84),(LIQ_B,LIQ_G,LIQ_P,LIQ_B)[k%4]);b.box((x-.05,-.19,.84),(x+.27,.19,.88),AMBER)
  b.cyl((x-.18,0,1.1),.04,.16,DARK);b.rod((x-.18,0,1.02),(x-.18,0,.82),.004,CHROME)
 b.box((L/2-.3,-.32,.0),(L/2+.1,.0,.45),WHITE,.02)
 for k in range(3):b.rod((L/2-.2+k*.08,-.15,.45),(L/2-.4-k*.5,-.1,.95),.006,mat('PTFE tube',(.9,.9,.85),.4))
 return b.done(name,M)
glovebox('V9 | Nov2 R&D glovebox',place(128.6,wy-.45,.96))
mixer_settler('V9 | Nov2 R&D solvent-extraction rig',place(113.7,wy-.75,.96))
print('NOV2 R&D back wall: 3 screens, 3 reactor rigs, rotary evaporator, glovebox, solvent-extraction rig',flush=True)

# P. QA/QC (from the client's video: an ICP-OES with flex exhaust duct and autosampler, a UV-Vis, PC workstations
# with a printer, black worktops on blue cabinets).
LBLUE=mat('logo blue',(.1,.45,.75),.4);ALU=mat('aluminium flex duct',(.75,.76,.78),.35,.9)
SMOKE=mat('smoked glass',(.05,.06,.07),.05,trans=.4,ior=1.5);ARGON=mat('argon cylinder',(.22,.24,.27),.45,.3);GREEN=mat('cylinder shoulder',(.1,.3,.15),.45)
LIDG=mat('green lid',(.1,.5,.2),.45);BAGM=mat('black mass sample bag',(.04,.04,.045),.4,trans=.15)
def instrument_bench(name,M,L):
 b=B();b.box((-L/2,-.36,.1),(L/2,.4,.86),WHITE);b.box((-L/2+.03,-.33,0),(L/2-.03,.4,.1),DARK)
 n=int(L/.6)
 for k in range(n):
  x0=-L/2+k*L/n+.01;x1=x0+L/n-.02;b.box((x0,-.375,.12),(x1,-.36,.84),BLUECAB,.004)
  hx=x1-.05 if k%2 else x0+.03;b.box((hx,-.39,.6),(hx+.02,-.375,.78),CHROME)
 b.box((-L/2-.02,-.42,.86),(L/2+.02,.42,.9),GRAN,.004);return b.done(name,M)
def icp_oes(name,M):
 b=B()
 b.box((-.4,-.3,0),(.4,.37,.42),GREYW,.01);b.box((-.3,-.31,.04),(.12,-.29,.38),DARK)
 b.box((.14,-.33,.1),(.3,-.29,.24),DARK,.01)
 for k in range(3):b.cyl((.22,-.335,.14+k*.035),.012,.03,GREYW,axis='Y')
 for k in range(3):b.rod((.18+k*.03,-.32,.24),(-.1+k*.05,-.32,.36),.003,mat('pump tubing',(.9,.6,.2),.4))
 b.cyl((-.1,-.3,.22),.03,.14,GLASS)
 b.box((-.44,-.37,.42),(.44,.37,.98),WHITE,.03);b.box((-.38,-.376,.6),(.38,-.36,.78),SMOKE,.004)
 b.box((-.4,-.376,.9),(-.18,-.37,.93),LBLUE);b.box((.42,-.3,.5),(.441,.3,.9),GREYW)
 for k in range(8):b.box((.441,-.25+k*.06,.55),(.445,-.22+k*.06,.85),DARK)
 b.box((-.14,-.02,.98),(.14,.26,1.08),GREYW,.01);b.cyl((0,.12,1.1),.08,.05,ALU)
 return b.done(name,M)
def autosampler(name,M):
 b=B();b.box((-.3,-.22,0),(.3,.23,.05),WHITE,.01)
 for sx in(-1,1):
  for sy in(-1,1):b.box((sx*.29-.012,sy*.22-.012,.05),(sx*.29+.012,sy*.22+.012,.5),WHITE)
 b.box((-.3,-.22,.48),(.3,.23,.5),WHITE);b.box((-.28,.08,.42),(.28,.12,.47),WHITE);b.box((.02,.03,.2),(.06,.12,.47),WHITE);b.rod((.04,.03,.2),(.04,.03,.12),.002,CHROME)
 for i in range(4):
  for j in range(7):
   for kk in range(3):
    x,y=-.25+i*.135+kk*.035,-.17+j*.035;b.cyl((x,y,.1),.008,.1,GLASS,seg=8);b.cyl((x,y,.155),.009,.012,(RED,PTFE,ORANGE)[(i+j)%3],seg=8)
 b.box((-.3,-.225,.05),(.3,-.22,.48),GLASS);b.box((-.3,.225,.05),(.3,.23,.48),GLASS);b.box((-.305,-.22,.05),(-.3,.23,.48),GLASS);b.box((.3,-.22,.05),(.305,.23,.48),GLASS)
 return b.done(name,M)
def uv_vis(name,M):
 b=B();b.box((-.24,-.28,0),(.24,.28,.2),WHITE,.03);b.box((-.24,-.282,.0),(.24,-.26,.08),GREYP,.01);b.box((-.2,-.24,.2),(.06,.12,.225),GREYP,.01);b.box((.12,-.283,.14),(.21,-.28,.17),LBLUE);return b.done(name,M)
def xrf(name,M):
 b=B();b.box((-.28,-.3,0),(.28,.3,.32),GREYP,.03);b.box((-.24,-.26,.32),(.24,.22,.4),DARK,.03);b.box((.1,-.302,.2),(.24,-.3,.28),LCD);b.box((-.24,-.302,.24),(-.05,-.3,.26),LBLUE);return b.done(name,M)
def muffle_furnace(name,M):
 b=B();b.box((-.25,-.3,0),(.25,.3,.6),GREYP,.02);b.box((-.22,-.31,.05),(.08,-.3,.5),DARK,.01);b.box((.04,-.33,.2),(.07,-.31,.35),CHROME)
 b.box((.11,-.305,.35),(.23,-.3,.55),WHITE);b.box((.13,-.307,.48),(.21,-.305,.52),LED_R);b.cyl((.2,0,.65),.03,.1,STEEL);return b.done(name,M)
def drying_oven(name,M):
 b=B();b.box((-.32,-.3,0),(.32,.3,.78),WHITE,.02);b.box((-.3,-.31,.04),(.18,-.3,.72),GREYW,.01);b.box((-.24,-.315,.2),(.12,-.31,.6),SMOKE)
 b.box((.21,-.305,.45),(.3,-.3,.7),DARK);b.box((.22,-.307,.62),(.29,-.305,.66),LED_R);b.box((.14,-.33,.3),(.16,-.315,.5),CHROME);return b.done(name,M)
def digestion_block(name,M):
 b=B();b.box((-.2,-.15,0),(.2,.15,.12),GREYP,.01);b.box((-.18,-.13,.12),(.18,.13,.2),STEEL)
 for i in range(4):
  for j in range(3):b.cyl((-.135+i*.09,-.08+j*.08,.3),.014,.3,GLASS,seg=10);b.cyl((-.135+i*.09,-.08+j*.08,.2),.012,.05,LIQ_G,seg=10)
 b.box((.22,-.12,0),(.38,.1,.14),WHITE,.01);b.box((.24,-.122,.08),(.36,-.12,.12),LCD);return b.done(name,M)
def ph_meter(name,M):
 b=B();b.box((-.1,-.09,0),(.1,.09,.06),WHITE,.01);b.box((-.07,-.092,.03),(.07,-.09,.055),LCD);b.rod((.07,.05,.06),(.07,.05,.35),.006,CHROME);b.rod((.07,.05,.33),(.0,-.02,.33),.005,CHROME)
 b.cyl((0,-.02,.24),.006,.16,GLASS);beaker(b,(0,-.02,.06),.03,.07,LIQ_B,.6);return b.done(name,M)
def printer(name,M):
 b=B();b.box((-.2,-.18,0),(.2,.2,.24),DARK,.02);b.box((-.15,-.25,.02),(.15,-.18,.05),HDPE);b.box((-.14,-.185,.18),(.14,-.18,.2),CAST);return b.done(name,M)
def chiller(name,M):
 b=B();b.box((-.2,-.28,0),(.2,.28,.62),WHITE,.02);b.box((-.17,-.285,.05),(.17,-.28,.35),DARK)
 for k in range(8):b.box((-.16,-.29,.07+k*.035),(.16,-.285,.085+k*.035),GREYP)
 b.box((-.1,-.285,.45),(.1,-.28,.55),LCD);return b.done(name,M)
def argon_rack(name,M,n=3):
 # argon cylinders with regulators, chained to a wall bracket (local +y is the wall)
 b=B()
 for k in range(n):
  x=-(n-1)*.15+k*.3;b.cyl((x,0,.72),.115,1.36,ARGON,seg=24);b.sphere((x,0,1.4),.115,GREEN,(1,1,.6));b.cyl((x,0,1.5),.025,.08,CHROME)
  b.box((x-.04,-.03,1.52),(x+.04,.03,1.58),CHROME,.008);b.cyl((x-.03,-.035,1.6),.025,.015,WHITE,axis='Y');b.cyl((x+.03,-.035,1.6),.025,.015,WHITE,axis='Y')
 for z in(.9,1.25):
  b.box((-n*.15-.05,.11,z),(n*.15+.05,.14,z+.04),STEEL);b.rod((-n*.15,-.12,z+.02),(n*.15,-.12,z+.02),.006,CHROME)
  for sx in(-1,1):b.rod((sx*n*.15,-.12,z+.02),(sx*(n*.15+.03),.12,z+.02),.006,CHROME)
 return b.done(name,M)
def fridge(name,M):
 b=B();W,D,H=.35,.36,1.95
 b.box((-W,-D,0),(W,D,H),WHITE,.015);b.box((-W+.04,-D+.02,.12),(W-.04,D-.04,H-.2),mat('fridge interior',(.85,.88,.9),.3,emit=(.8,.88,1),strength=1.4))
 for z in(.45,.8,1.15,1.5):
  b.box((-W+.05,-D+.05,z),(W-.05,D-.05,z+.012),GLASS)
  for k in range(5):bottle(b,(-W+.12+k*.11,-.05+(k%2)*.12,z+.012),.03,.2 if k%2 else .14,(HDPE,AMBER,GLASS)[k%3],(PTFE,DARK,ORANGE)[k%3])
 b.box((-W,-D-.03,.1),(W,-D,.14),GREYP);b.box((-W,-D-.03,H-.22),(W,-D,H-.18),GREYP)
 for sx in(-1,1):b.box((sx*W-(.04 if sx>0 else 0),-D-.03,.1),(sx*W+(0 if sx>0 else .04),-D,H-.18),GREYP)
 b.box((-W+.04,-D-.02,.14),(W-.04,-D-.012,H-.22),GLASS)
 b.box((W-.07,-D-.07,.6),(W-.05,-D-.03,1.4),CHROME,.008);b.box((-.15,-D-.002,H-.14),(.15,-D,H-.06),LCD)
 return b.done(name,M)
def sample_shelving(name,M):
 b=B();W,D,H=.5,.225,1.9;JAR=[HDPE,AMBER,HDPE];LID=[PTFE,RED,LIDG]
 for sx in(-1,1):
  for sy in(-1,1):b.box((sx*W-.02,sy*D-.02,0),(sx*W+.02,sy*D+.02,H),GREYP)
 for zi,z in enumerate((.08,.5,.9,1.3,1.7)):
  b.box((-W,-D,z),(W,D,z+.025),GREYP)
  for k in range(int(2*W/.11)):
   x=-W+.07+k*.11
   if (k+zi)%5==4:b.box((x-.05,-.15,z+.025),(x+.05,.12,z+.06),BAGM,.01)
   else:bottle(b,(x,-.05,z+.025),.04,.14,JAR[k%3],LID[(k+zi)%3])
 return b.done(name,M)
FLEX=mat('flex duct ribs',(.75,.76,.78),.35,.9);ft=FLEX.node_tree;fb=ft.nodes['Principled BSDF'];wv=ft.nodes.new('ShaderNodeTexWave');wv.inputs['Scale'].default_value=60
tc=ft.nodes.new('ShaderNodeTexCoord');ft.links.new(tc.outputs['UV'],wv.inputs['Vector']);bu=ft.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.6;ft.links.new(wv.outputs['Fac'],bu.inputs['Height']);ft.links.new(bu.outputs['Normal'],fb.inputs['Normal'])
def flex_duct(name,pts,r=.075):
 cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=4
 sp=cu.splines.new('NURBS');sp.points.add(len(pts)-1)
 for p_,c in zip(sp.points,pts):p_.co=(*c,1)
 sp.order_u=3;sp.use_endpoint_u=True;sp.resolution_u=16;cu.materials.append(FLEX)
 o=bpy.data.objects.new(name,cu);col.objects.link(o);lo,hi=bbox(o);mark(lo,hi);ITEMS.append((o,lo,hi));return o
POSTER=mat('periodic table poster',(1,1,1),.6,image='periodic_table.png',strength=.12)
def poster(name,M,w,h):
 b=B();b.screen(-w/2,w/2,0,h,-.003,POSTER);b.box((-w/2-.01,-.002,-.01),(w/2+.01,0,h+.01),WHITE);return b.done(name,M)

wx=ray((100,-20,2),(-1,0,0))[0].x;QF=.96;top=QF+.9;ROTW=math.pi/2   # west wall; benches face into the room (+x)
def west(by,lx,ly,z):return place(wx+.42,by,z,ROTW)@Matrix.Translation((lx,ly,0))
def wxy(by,lx,ly):p=west(by,lx,ly,0).translation;return p.x,p.y
# 1. ICP bench: ICP-OES with its autosampler, exhaust duct, chiller and argon supply; its PC and printer; UV-Vis.
instrument_bench('V9 | Nov2 QA/QC ICP bench',place(wx+.42,-19.8,QF,ROTW),7.2)
icp=west(-19.8,-2.2,.02,top);icp_oes('V9 | Nov2 QA/QC ICP-OES',icp);autosampler('V9 | Nov2 QA/QC ICP autosampler',west(-19.8,-1.3,0,top))
pc_set('V9 | Nov2 QA/QC ICP workstation',*wxy(-19.8,.1,-.05),top,ROTW,'icp',tower=False)
pc_tower('V9 | Nov2 QA/QC ICP PC',west(-19.8,.75,.15,top));printer('V9 | Nov2 QA/QC printer',west(-19.8,1.45,.05,top))
uv_vis('V9 | Nov2 QA/QC UV-Vis',west(-19.8,2.6,0,top));pc_set('V9 | Nov2 QA/QC UV-Vis workstation',*wxy(-19.8,3.25,-.05),top,ROTW,'uvvis',tower=False)
d0=icp@Vector((0,.12,1.12))
flex_duct('V9 | Nov2 QA/QC ICP exhaust duct',[d0,d0+Vector((.12,.05,.6)),d0+Vector((.04,-.08,1.3)),d0+Vector((.15,0,1.9)),Vector((d0.x+.12,d0.y,5.57))])
b=B();b.cyl((0,0,0),.13,.06,ALU);b.done('V9 | Nov2 QA/QC duct ceiling collar',place(d0.x+.12,d0.y,5.55))
chiller('V9 | Nov2 QA/QC ICP chiller',place(wx+.32,-23.85,QF,ROTW))
b=B();b.rod((0,0,.35),(0,1.6,.88),.012,RUBBER);b.rod((.05,0,.35),(.05,1.6,.92),.012,RUBBER);b.done('V9 | Nov2 QA/QC chiller hoses',place(wx+.22,-23.6,QF))
argon_rack('V9 | Nov2 QA/QC argon cylinders',place(wx+.16,-15.3,QF,ROTW))
poster('V9 | Nov2 QA/QC periodic table',place(wx+.004,-20.6,2.5,ROTW),1.5,.92)
# 2. Analytical bench: XRF, two moisture analysers, the LIMS PC, a digestion block, a pH meter, tube racks.
instrument_bench('V9 | Nov2 QA/QC analytical bench',place(wx+.42,-36.4,QF,ROTW),7.2)
xrf('V9 | Nov2 QA/QC XRF analyser',west(-36.4,-2.6,0,top))
moisture_analyser('V9 | Nov2 QA/QC moisture analyser',west(-36.4,-1.85,0,top));moisture_analyser('V9 | Nov2 QA/QC moisture analyser',west(-36.4,-1.35,0,top))
pc_set('V9 | Nov2 QA/QC LIMS workstation',*wxy(-36.4,-.1,-.05),top,ROTW,'lims')
digestion_block('V9 | Nov2 QA/QC digestion block',west(-36.4,1.35,0,top));ph_meter('V9 | Nov2 QA/QC pH meter',west(-36.4,2.25,0,top))
tube_rack('V9 | Nov2 QA/QC tube rack',west(-36.4,2.85,-.1,top),ORANGE,CRATE,8)
# 3. Muffle furnace and drying oven on a steel table.
b=B();b.box((-.65,-.35,.68),(.65,.35,.72),STEEL)
for sx in(-1,1):
 for sy in(-1,1):b.box((sx*.62-.02,sy*.32-.02,0),(sx*.62+.02,sy*.32+.02,.68),STEEL)
b.box((-.62,-.32,.15),(.62,.32,.17),STEEL);b.done('V9 | Nov2 QA/QC furnace table',place(wx+.37,-42.0,QF,ROTW))
muffle_furnace('V9 | Nov2 QA/QC muffle furnace',place(wx+.37,-42.0,QF,ROTW)@Matrix.Translation((-.32,0,.72)))
drying_oven('V9 | Nov2 QA/QC drying oven',place(wx+.37,-42.0,QF,ROTW)@Matrix.Translation((.3,0,.72)))
# 4. Sample store and refrigerators in the gaps between the sample cabinets on the north wall.
cabs=sorted([o for o in s.objects if o.name.startswith('Sample storage') and not o.hide_render and bbox(o)[0].y>-8],key=lambda o:bbox(o)[0].x)
ny=ray((99.5,-8,2),(0,1,0))[0].y;gaps=[(bbox(a)[1].x,bbox(b_)[0].x) for a,b_ in zip(cabs,cabs[1:])]
for k,(g0,g1) in enumerate(gaps):
 c=(g0+g1)/2
 for dx in((-.4,.4) if k==0 else (-.55,.55)):
  if k==0:fridge('V9 | Nov2 QA/QC sample refrigerator',place(c+dx,ny-.4,QF))
  else:sample_shelving('V9 | Nov2 QA/QC sample shelving',place(c+dx,ny-.25,QF))
# 5. QA/QC benches: black tops along their whole length, a PC and blue tube racks on each.
for o in [o for o in s.objects if o.name.startswith('Laboratory bench') and not o.hide_render and o.type=='MESH']:
 lo,hi=bbox(o);c=(lo+hi)/2
 if not(QA[0]<c.x<QA[1] and QA[2]<c.y<QA[3]):continue
 sf=next((w for w in surfaces(QA) if abs((bbox(w)[0].y+bbox(w)[1].y)/2-c.y)<.3),None)
 spans=((lo.x,bbox(sf)[0].x),(bbox(sf)[1].x,hi.x)) if sf else ((lo.x,hi.x),)
 for a,b_ in spans:
  if b_-a>.1:cb=B();cb.box((a,lo.y,hi.z),(b_,hi.y,hi.z+.003),GRAN);cb.done('Laboratory work surface cap',Matrix())
for i,sf in enumerate(sorted(surfaces(QA),key=lambda o:bbox(o)[0].y)):
 lo,hi=bbox(sf);cy=(lo.y+hi.y)/2;rot,side=front_rot(sf)
 x=take(sf,1.5,prefer=hi.x-1.0)
 if x is not None:pc_set(f'V9 | Nov2 QA/QC bench workstation {i}',x,cy+side*.05,hi.z,rot,('lims','icp','uvvis')[i%3])
 for k in range(2):
  x=take(sf,.32,prefer=lo.x+1.2+k*1.5)
  if x is not None:tube_rack(f'V9 | Nov2 QA/QC blue tube rack {i}-{k}',place(x,cy+side*.1,hi.z,rot),ORANGE,CRATE,8)
print('NOV2 QA/QC: ICP station, analytical bench, furnace table, sample store in',len(gaps),'gaps, bench PCs',flush=True)

# Q. Mechanical processing.
s.frame_set(1)
BAG=bpy.data.collections['V9 | FIBC black mass bag']
def bag(name,x,y,z,rot=0.,coll=None):
 e=bpy.data.objects.new(name,None);(coll or col).objects.link(e);e.instance_type='COLLECTION';e.instance_collection=BAG
 e.matrix_world=place(x,y,z,rot);mark(Vector((x-.75,y-.75,z)),Vector((x+.75,y+.75,z+1.45)));return e
PAINT=bpy.data.materials.get('V9 walkway line paint') or bpy.data.materials.get('yellow')
def bay_lines(name,cx,cy,w,d,rot,z):
 b=B()
 for lo,hi in(((-w/2,-d/2,0),(w/2,-d/2+.1,.003)),((-w/2,d/2-.1,0),(w/2,d/2,.003)),((-w/2,-d/2,0),(-w/2+.1,d/2,.003)),((w/2-.1,-d/2,0),(w/2,d/2,.003))):b.box(lo,hi,PAINT)
 return b.done(name,place(cx,cy,z,rot))
# The drums and the white IBC were a copy of the chemical hall's clutter: black mass bags in a marked bay instead.
staged=bpy.data.objects['V9 | Mechanical staged material'];c_=staged.instance_collection;W=staged.matrix_world@Matrix.Translation(-c_.instance_offset)
pts=[W@o.matrix_world@Vector(cc) for o in c_.all_objects if o.type=='MESH' and not o.hide_render for cc in o.bound_box]
mark(Vector([min(p[i] for p in pts) for i in range(3)]),Vector([max(p[i] for p in pts) for i in range(3)]));staged.hide_render=True;staged.hide_viewport=True;VL.depsgraph.update()
cx,cy=sum(p.x for p in pts)/len(pts),sum(p.y for p in pts)/len(pts);rot=staged.matrix_world.to_euler().z;R2=Matrix.Rotation(rot,2)
mf=ray((cx,cy,3),(0,0,-1))[0].z
for i in range(2):
 for j in range(4):
  p=Vector((cx,cy))+R2@Vector(((i-.5)*1.35,(j-1.5)*1.25));bag('V9 | Nov2 mechanical black mass bag',p.x,p.y,mf,rot+math.pi/2)
bay_lines('V9 | Nov2 mechanical bag bay line',cx,cy,3.3,5.6,rot,mf)
print('NOV2 mechanical: staged drums and IBC replaced by 8 bulk bags',flush=True)
# Shredders: the front hatch was white plastic on the blue machine; it is now painted steel like the body. The
# control panel stood 15 cm into the skid: it stands on the floor in front of the skid as a grey control cabinet.
HATCH=mat('shredder door enamel',(.02,.14,.3),.42,.1);CABG=mat('control cabinet grey',(.55,.57,.57),.5)
n=0
for skid in [o for o in s.objects if re.match(r'MP-\d\d skid$',o.name) and not o.hide_render]:
 tag=skid.name[:5];slo,shi=bbox(skid)
 h=bpy.data.objects.get(f'{tag} front access hatch')
 if h and not h.hide_render:h.data=h.data.copy();h.data.materials.clear();h.data.materials.append(HATCH);mark(*bbox(h))
 panel=bpy.data.objects.get(f'{tag} operator panel')
 if panel is None or panel.hide_render:continue
 plo,phi=bbox(panel);panel.data=panel.data.copy();panel.data.materials.clear();panel.data.materials.append(CABG)
 plo2,phi2=plo-Vector((.06,.2,.06)),phi+Vector((.06,.06,.06))   # the process screen is mounted 12 cm proud of it
 parts=[panel]+[o for o in s.objects if o is not panel and not o.hide_render and o.type in('MESH','CURVE','FONT') and not o.name.startswith((tag+' skid',tag+' shredder body',tag+' front access',tag+' drive',tag+' gearbox')) and (lambda b:all(plo2[i]<(b[0][i]+b[1][i])/2<phi2[i] for i in range(3)))(bbox(o))]
 for o in [o for o in parts if o.name.startswith('V6 | live trend')]:hide(o);parts.remove(o)
 fz=ray(((plo.x+phi.x)/2,slo.y-.6,2),(0,0,-1))[0].z
 d=Matrix.Translation((0,slo.y-.15-phi.y,fz-plo.z))
 for o in parts:mark(*bbox(o));o.matrix_world=d@o.matrix_world;mark(*bbox(o))
 n+=1
print('NOV2 mechanical: shredder hatches painted, control panels on the floor',n,flush=True)

# Animated parts (the press plates cycle open and shut, the forklifts drive) keep a transform only if their location
# keys get it too: every keyed location is moved the same way, in the object's parent space.
def fcurves_of(o):
 ad=o.animation_data
 if not ad or not ad.action:return []
 out=[]
 for Ly in getattr(ad.action,'layers',[]):
  for st in Ly.strips:
   cb=st.channelbag(ad.action_slot) if ad.action_slot else None
   if cb:out+=list(cb.fcurves)
 return out or list(getattr(ad.action,'fcurves',[]))
def xform(o,F):
 mark(*bbox(o));P=o.parent.matrix_world.copy() if o.parent else Matrix();T=P.inverted()@F@P
 locs={fc.array_index:fc for fc in fcurves_of(o) if fc.data_path=='location'}
 if locs:
  at=lambda f:Vector([locs[i].evaluate(f) if i in locs else o.location[i] for i in range(3)])
  new={}
  for i,fc in locs.items():
   for kp in fc.keyframe_points:
    f=kp.co[0];new[(i,f)]=(T@at(f))[i]
  for i,fc in locs.items():
   for kp in fc.keyframe_points:
    d=new[(i,kp.co[0])]-kp.co[1]
    for v in (kp.co,kp.handle_left,kp.handle_right):v[1]+=d
 o.matrix_world=F@o.matrix_world;mark(*bbox(o))

# R. Chemical: the filter presses at pilot size (0.45 of the 2 m-plate press), on the scale of the drums beside them.
# The guard rail keeps its height; the HMI's animated trend cursor is removed.
for tag,xr in(('FP-301',(55.4,67.0)),('FP-302',(93.4,105.0))):
 grp=[o for o in s.objects if not o.hide_render and o.type in('MESH','CURVE','FONT') and (o.name.startswith((tag,'V9 | '+tag)) or (xr[0]<(bbox(o)[0].x+bbox(o)[1].x)/2<xr[1] and 99.3<(bbox(o)[0].y+bbox(o)[1].y)/2<105.6 and bbox(o)[0].z<4 and o.name.startswith(('LCD bezel','LCD luminous','V6 | readable process','V6 | live trend'))))]
 feet=[o for o in grp if 'foot' in o.name];flo=Vector((min(bbox(o)[0].x for o in feet),min(bbox(o)[0].y for o in feet),min(bbox(o)[0].z for o in feet)));fhi=Vector((max(bbox(o)[1].x for o in feet),max(bbox(o)[1].y for o in feet),0))
 pv=Vector(((flo.x+fhi.x)/2,(flo.y+fhi.y)/2,flo.z));k=.45;anim=0
 for o in grp:
  if o.name.startswith('V6 | live trend'):hide(o);continue
  sc=(k,k,1) if 'guarded perimeter' in o.name else (k,k,k);anim+=bool(fcurves_of(o))
  xform(o,Matrix.Translation(pv)@Matrix.Diagonal((*sc,1))@Matrix.Translation(-pv))
 print('NOV2 chemical',tag,'scaled',len(grp),'parts to pilot size, animated',anim,flush=True)

# S. Warehouse: forklift A (driving slowly) carries a black mass bag; forklift B is parked. Both go where the final
# view sees them, on clear floor, and A's whole drive during the journey stays clear and in view.
WH=(-151.5,-12.5,-137.5,-52.5)
fk=[o for o in s.objects if re.match(r'(Forklift|Overhead guard)',o.name) and not o.hide_render and WH[2]<bbox(o)[0].y<WH[3] and WH[0]<bbox(o)[0].x<WH[1]]
A=[o for o in fk if bbox(o)[0].x<-60];Bf=[o for o in fk if bbox(o)[0].x>=-60]
pal=next(o for o in A if o.name.startswith('Forklift pallet'));forks=[o for o in A if o.name.startswith('Forklift fork')]
flo=Vector((min(bbox(o)[0].x for o in forks),min(bbox(o)[0].y for o in forks),0));fhi=Vector((max(bbox(o)[1].x for o in forks),max(bbox(o)[1].y for o in forks),max(bbox(o)[1].z for o in forks)))
hide(pal);cw=next(o for o in A if o.name.startswith('Forklift counterweight'))
e=bag('V9 | Nov2 forklift black mass bag',(flo.x+fhi.x)/2,(flo.y+fhi.y)/2-.05,fhi.z+.002,math.pi/2)
e.parent=cw;e.matrix_parent_inverse=cw.matrix_world.inverted()
def centre(objs):lo=Vector([min(bbox(o)[0][i] for o in objs) for i in range(3)]);hi=Vector([max(bbox(o)[1][i] for o in objs) for i in range(3)]);return Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
cA,cB=centre(A),centre(Bf)
cwf={fc.array_index:fc for fc in fcurves_of(cw) if fc.data_path=='location'}
drive=Vector([cwf[i].evaluate(191)-cwf[i].evaluate(1) if i in cwf else 0 for i in range(3)])
cam=Vector((-66,-125,2.65));fwd=(Vector((-100.6,-105.0,2.3))-cam);fwd.z=0;fwd.normalize();side=Vector((-fwd.y,fwd.x,0))
SR=(-104,-62,-126,-94)
obst=[]
for o in s.objects:
 if o.hide_render or o in A or o in Bf:continue
 if o.type=='MESH':lo,hi=bbox(o)
 elif o.type=='EMPTY' and o.instance_collection:q=o.matrix_world.translation;lo,hi=q-Vector((.65,.65,0)),q+Vector((.65,.65,1.45))
 else:continue
 if hi.x>SR[0] and lo.x<SR[1] and hi.y>SR[2] and lo.y<SR[3] and hi.z>1.05 and lo.z<3.9 and (hi.x-lo.x)*(hi.y-lo.y)<400:obst.append((lo,hi))
def free(lo2,hi2):return not any(lo.x<hi2.x and hi.x>lo2.x and lo.y<hi2.y and hi.y>lo2.y for lo,hi in obst)
def seen(q):
 d=q-cam;hit,_=ray(cam,d,d.length);return hit is None or (hit-cam).length>d.length-1.0
def body_seen(q,load=False):
 # the machine itself, not just its mast top: chassis, seat and (for A) the bag on the forks
 pts=[q+Vector((0,0,.7)),q+Vector((0,.6,1.2)),q+Vector((.4,0,.9)),q+Vector((-.4,0,.9))]+([q+Vector((0,-1.15,.9)),q+Vector((0,-1.15,1.5))] if load else [])
 return all(seen(x) for x in pts)
def angle(q):d=(q-cam);d.z=0;return math.degrees(fwd.angle(d.normalized()))
# The final view looks across the rack rows: the open floor it sees is the aisle in front of the first rack
# (y -121 to -118). A is turned to drive along it, past the camera's line of sight. B stands in the open aisle
# beyond the first rack, ahead of the camera as it comes in through the dock door (in the background of the pan).
spotA,spotB=Vector((-79.0,-119.6,cA.z)),Vector((-70.0,-108.0,cB.z));turn=Matrix.Rotation(-math.pi/2,4,'Z')
drive=Matrix.Rotation(-math.pi/2,3,'Z')@drive
for o in A:xform(o,Matrix.Translation(spotA)@turn@Matrix.Translation(-cA))
for o in Bf:o.animation_data_clear();xform(o,Matrix.Translation(spotB)@turn@Matrix.Translation(-cB))
okA=free(Vector((min(spotA.x,spotA.x+drive.x)-2.3,spotA.y-.8,0)),Vector((max(spotA.x,spotA.x+drive.x)+2.3,spotA.y+.8,0)))
print('NOV2 warehouse check: A lane clear',okA,'A seen at start/end',body_seen(spotA),body_seen(spotA+drive),'B seen',body_seen(spotB),flush=True)
print('NOV2 warehouse: forklift A (with bag, driving',round(drive.length,1),'m) at',spotA and tuple(round(v,1) for v in spotA.xy),'; forklift B parked at',spotB and tuple(round(v,1) for v in spotB.xy),flush=True)

# More carton loads in view become black mass bags (on their pallets, at the same rack positions).
VLc=VL.depsgraph;VLc.update();seen=set()
for lens in(24,35):
 hw=18/lens
 for i in range(48):
  for j in range(27):
   u,v=(i+.5)/48*2-1,(j+.5)/27*2-1;d=(fwd+side*(-u*hw)+Vector((0,0,1))*(-v*hw*9/16)+Vector((0,0,-.01))).normalized()
   hit,o=ray(cam,d,60)
   if o and o.name.startswith('Contained material pallet'):seen.add(o)
nb=0
for o in seen:
 lo,hi=bbox(o)
 if hi.z-lo.z<.5:continue
 hide(o);bag('V9 | Nov2 warehouse black mass bag',(lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z,0 if hi.x-lo.x>hi.y-lo.y else math.pi/2);nb+=1
print('NOV2 warehouse: carton loads in view replaced by bags',nb,flush=True)

s['v9_nov2_regions']=json.dumps(regions);s['v9_nov2_fixed']=True
