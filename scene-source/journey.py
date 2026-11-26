"""Build a campus-overview -> building-interior camera journey in Giga_Mines_Refining_Journey_v9.blend and render it.

blender -b factory/Giga_Mines_Refining_Journey_v9.blend -P journey.py -- --dest refining --probe 0,60,120,191 --width 960
blender -b factory/Giga_Mines_Refining_Journey_v9.blend -P journey.py -- --dest refining --render --width 1920 --samples 48

Every destination starts from the same overview key, so all journeys share one overview still. Camera keys are
positions and look-at targets. The flight speed follows height above ground, as a drone pilot would fly it:
fast while high over the campus, slowing as it descends towards the entrance.
"""
import bpy,math,json,sys,argparse
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
OUT=ROOT/'factory'/'v9-journey'
FPS=24;SECONDS=8.0;FRAMES=int(FPS*SECONDS)
OVERVIEW=((330,-380,330),(0,20,0),36)      # shared first key: the campus overview still, all six buildings in frame
# Each destination: keys after the overview as (position, look-at target, lens mm); 'portal' (x, y) and 'inward'
# (unit x, y) place the doorway for the daylight-to-interior exposure change; 'hotspot' is the overview label point;
# 'box' the building extents for the clickable outline; 'floor' the interior floor height.
DESTINATIONS={
 'chemical':{'keys':[
   ((150,-55,74),(52,108,8),28),
   ((60,30,30),(40,100,4),25),
   ((41.5,64.5,14),(38.8,110,3.4),24),      # clear of the extraction hall roof (top ~8.4 m, front edge y 67)
   ((39.3,77.5,4.2),(38.6,112,3.3),24),      # down into the forecourt, lined up with the portal
   ((38.4,85.5,2.75),(40.5,115,3.1),24),     # through the 7 m portal
   ((46.0,90.0,2.65),(66.6,141.0,5.05),35),  # eye level, 1.65 m above the hall floor: drums, tanks and filter press in one 35 mm view
  ],'portal':(38,86),'inward':(0,1),'hotspot':(80,118,27.5),'box':((32,128),(87,203),(0,26.5)),'floor':1.0},
 'research':{'keys':[
   ((230,-200,60),(150,-110,6),28),
   ((150,-150,14),(141,-110,3),25),
   ((141.2,-128,3.2),(141,-100,2.9),24),     # over the forecourt, lined up with the 4.2 m portal
   ((141,-115,2.65),(138,-95,2.8),24),
   ((124,-96,2.65),(106,-80,1.9),35),        # eye level beside the instrument benches
  ],'portal':(141,-116),'inward':(0,1),'hotspot':(110,-100,12),'box':((68,152),(-116,-74),(0,11.3)),'floor':1.0},
 'quality':{'keys':[
   ((240,-170,70),(130,-40,6),28),
   ((131,-80,18),(126,-40,3),25),            # above the R&D roof (11.1 m), then down into the yard behind it
   ((126.1,-58,3.0),(126,-30,2.9),24),
   ((126,-45,2.65),(122,-25,2.8),24),        # through the 3 m portal
   ((116,-39,2.65),(100,-17,2.0),35),
  ],'portal':(126,-46),'inward':(0,1),'hotspot':(110,-28,12),'box':((90.5,129.5),(-46,-4),(0,11.3)),'floor':1.0,
  'exposure':-.45},                          # daylight from the glazed facade already fills this lab
 'people':{'keys':[
   ((150,-300,70),(40,-170,10),28),
   ((36,-215,9),(35,-170,4),25),
   ((35,-188,3.4),(35,-160,3.6),24),         # under the entrance canopy (soffit 5.5 m)
   ((35,-175.2,3.3),(33,-150,6),24),         # through the open automatic doors
   ((33,-171,6.2),(24,-160,8.6),24),         # rising in the atrium in front of reception
   ((29.5,-170.5,9.85),(15,-150,8.6),25),     # over the first-floor glass balustrade (top 8.2 m)
   ((21.5,-173,8.70),(8,-143,7.95),35),      # eye level, 1.65 m above the operations control room floor (7.05)
  ],'portal':(35,-176),'inward':(0,1),'hotspot':(35,-155,22),'box':((-7,77),(-176,-134),(0,21)),'floor':1.1},
 'mechanical':{'keys':[
   ((120,-150,80),(-30,-40,5),28),
   ((10,-40,16),(-50,-30,4),25),             # east of both halls, then west along the service road
   ((-40,-39,6),(-63,-26,3.5),24),
   ((-60,-34,3.3),(-63,-10,3),24),           # turning north to the 7 m portal
   ((-63,-25,2.7),(-64,0,3),24),
   ((-60,-8,2.65),(-96,22,4.6),35),           # eye level: staged material in front, the shredder line behind
  ],'portal':(-63,-26),'inward':(0,1),'hotspot':(-80,20,21),'box':((-149.5,-10.5),(-26,86),(0,20.3)),'floor':1.0},
 'warehouse':{'keys':[
   ((100,-280,80),(-60,-140,5),28),
   ((-50,-230,20),(-69,-140,4),25),
   ((-69,-160,4),(-69,-125,3.2),24),         # across the loading court, beside the docked lorry
   ((-69,-137,2.7),(-72,-115,3),24),
   ((-66,-125,2.65),(-100.6,-105.0,2.3),35), # eye level: the black mass bag bay in front, racking behind
  ],'portal':(-69,-137.5),'inward':(0,1),'hotspot':(-82,-100,17),'box':((-151.5,-12.5),(-137.5,-52.5),(0,16.3)),'floor':1.0},
}
ORDER=['research','quality','people','mechanical','chemical','warehouse']   # as on the live embed
BUILDINGS=[((32,128),(87,203),1.0),((68,152),(-116,-74),1.0),((90.5,129.5),(-46,-4),1.0),((-149.5,-10.5),(-26,86),1.0),
 ((-151.5,-12.5),(-137.5,-52.5),1.0),((-7,77),(-176,-134),1.1),((13,146),(23,67),1.0)]
EXPOSURE=(-.5,-.12)         # exterior, interior

def catmull(points,alpha=.5):
 pts=[Vector(p) for p in points];pts=[pts[0]*2-pts[1]]+pts+[pts[-1]*2-pts[-2]]
 def seg(i,t):
  p0,p1,p2,p3=pts[i:i+4]
  def tj(ti,a,b):return ti+max((b-a).length,1e-4)**alpha
  t0=0;t1=tj(t0,p0,p1);t2=tj(t1,p1,p2);t3=tj(t2,p2,p3);u=t1+(t2-t1)*t
  a1=(t1-u)/(t1-t0)*p0+(u-t0)/(t1-t0)*p1;a2=(t2-u)/(t2-t1)*p1+(u-t1)/(t2-t1)*p2;a3=(t3-u)/(t3-t2)*p2+(u-t2)/(t3-t2)*p3
  b1=(t2-u)/(t2-t0)*a1+(u-t0)/(t2-t0)*a2;b2=(t3-u)/(t3-t1)*a2+(u-t1)/(t3-t1)*a3
  return (t2-u)/(t2-t1)*b1+(u-t1)/(t2-t1)*b2
 n=len(points)-1
 def f(u):
  u=min(max(u,0),n-1e-9);i=int(u);return seg(i,u-i)
 return f,n

def ground(p):
 for (x0,x1),(y0,y1),fl in BUILDINGS:
  if x0<p.x<x1 and y0<p.y<y1 and p.z<fl+12:return fl
 return 0.1

def build_path(D):
 KEYS=[OVERVIEW]+D['keys']
 P,n=catmull([k[0] for k in KEYS]);T,_=catmull([k[1] for k in KEYS])
 px,py=D['portal'];ix,iy=D['inward']
 N=6000;us=[n*i/N for i in range(N+1)];cost=[0.0];prev=P(0)
 for u in us[1:]:
  p=P(u);h=max(p.z-ground(p),2.2);cost.append(cost[-1]+(p-prev).length/h**.78);prev=p
 total=cost[-1]
 def u_at(c):
  lo,hi=0,N
  while hi-lo>1:
   m=(lo+hi)//2
   if cost[m]<c*total:lo=m
   else:hi=m
  span=cost[hi]-cost[lo] or 1;return us[lo]+(us[hi]-us[lo])*((c*total-cost[lo])/span)
 frames=[]
 for f in range(FRAMES):
  t=f/(FRAMES-1);e=(1-math.cos(math.pi*t))/2
  e=.82*e+.18*(t*t*(3-2*t))
  u=u_at(e);i=min(int(u),n-1);lens=KEYS[i][2]+(KEYS[i+1][2]-KEYS[i][2])*(u-i)
  p=P(u);into=(p.x-px)*ix+(p.y-py)*iy;inside=min(1,max(0,(into+6)/12)) if p.z<D['floor']+11 else 0;inside=inside*inside*(3-2*inside)
  inner=D.get('exposure',EXPOSURE[1])
  frames.append((p,T(u),lens,EXPOSURE[0]+(inner-EXPOSURE[0])*inside,u))
 return frames

def setup(args):
 s=bpy.context.scene
 for l in s.view_layers:l.use='Complete' in l.name
 s.render.fps=FPS;s.frame_start=0;s.frame_end=FRAMES-1
 s.render.engine='CYCLES';c=s.cycles;c.samples=args.samples;c.adaptive_threshold=.025;c.use_denoising=True
 try:c.denoiser='OPENIMAGEDENOISE';c.denoising_prefilter='ACCURATE';c.denoising_use_gpu=True
 except Exception:pass
 c.max_bounces=8;c.diffuse_bounces=4;c.glossy_bounces=4;c.transmission_bounces=8;c.sample_clamp_indirect=6
 c.use_animated_seed=False;s.render.use_persistent_data=True
 p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
 for d in p.devices:d.use=d.type=='OPTIX'
 c.device='GPU'
 s.render.resolution_x=args.width;s.render.resolution_y=round(args.width*9/16);s.render.resolution_percentage=100
 s.render.use_motion_blur=args.render;s.render.motion_blur_shutter=.42
 s.render.film_transparent=False;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
 cd=bpy.data.cameras.new('V9 journey');cd.clip_start=.08;cd.clip_end=12000;cd.sensor_fit='HORIZONTAL';cd.sensor_width=36
 cam=bpy.data.objects.new('V9 | Journey camera',cd);s.collection.objects.link(cam);cam.rotation_mode='QUATERNION';s.camera=cam
 frames=build_path(DESTINATIONS[args.dest])
 for f,(pos,tgt,lens,exp,u) in enumerate(frames):
  cam.location=pos;cam.rotation_quaternion=(tgt-pos).to_track_quat('-Z','Y');cd.lens=lens;s.view_settings.exposure=exp
  cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cd.keyframe_insert('lens',frame=f)
  s.view_settings.keyframe_insert('exposure',frame=f)
 for a in (cam.animation_data.action,cd.animation_data.action,s.animation_data.action):
  try:
   for fc in a.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  except AttributeError:
   pass
 return s,cam,frames

def hull(pts):
 pts=sorted(set(pts))
 def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
 lo,up=[],[]
 for p in pts:
  while len(lo)>1 and cross(lo[-2],lo[-1],p)<=0:lo.pop()
  lo.append(p)
 for p in reversed(pts):
  while len(up)>1 and cross(up[-2],up[-1],p)<=0:up.pop()
  up.append(p)
 return [list(p) for p in lo[:-1]+up[:-1]]
def metadata(s,cam,frames,dest):
 D=DESTINATIONS[dest];KEYS=[OVERVIEW]+D['keys'];box=D['box']
 s.frame_set(0);hs=world_to_camera_view(s,cam,Vector(D['hotspot']))
 info={'fps':FPS,'frames':FRAMES,'duration':FRAMES/FPS,'aspect':16/9,
  'hotspot':{'x':round(hs.x,4),'y':round(1-hs.y,4)},
  'hall':hull([(round(q.x,4),round(1-q.y,4)) for q in (world_to_camera_view(s,cam,Vector((x,y,z))) for x in box[0] for y in box[1] for z in box[2])]),
  'keys':[{'position':list(k[0]),'target':list(k[1]),'lens':k[2]} for k in KEYS],
  'path':[{'frame':f,'position':[round(v,2) for v in p],'height':round(p.z-ground(p),2)} for f,(p,t,l,e,u) in enumerate(frames) if f%12==0 or f==FRAMES-1]}
 OUTD.mkdir(parents=True,exist_ok=True);(OUTD/'journey.json').write_text(json.dumps(info,indent=1))
 print('HOTSPOT',info['hotspot'],flush=True)
 for f in range(0,FRAMES,16):print('PATH',f,[round(v,1) for v in frames[f][0]],'exp',round(frames[f][3],2),flush=True)

argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap=argparse.ArgumentParser();ap.add_argument('--dest',default='chemical',choices=sorted(DESTINATIONS));ap.add_argument('--probe',default='');ap.add_argument('--render',action='store_true')
ap.add_argument('--width',type=int,default=960);ap.add_argument('--samples',type=int,default=24);ap.add_argument('--start',type=int,default=0);ap.add_argument('--end',type=int,default=-1)
ap.add_argument('--dir',default='frames');ap.add_argument('--stills',action='store_true');ap.add_argument('--pick',default='');ap.add_argument('--check',action='store_true');ap.add_argument('--interior-only',action='store_true');ap.add_argument('--pick-frame',type=int,default=-1)
args=ap.parse_args(argv)
OUTD=OUT/args.dest
s,cam,frames=setup(args);metadata(s,cam,frames,args.dest)
# Ray casts must see what is rendered: use the rendered view layer's depsgraph, not the active layer's.
VL=next(l for l in s.view_layers if l.use);dg=VL.depsgraph;dg.update()
def hit(o,d,dist):
 ok,loc,nrm,idx,obj,mat=s.ray_cast(dg,o,d,distance=dist);return (obj.name,round((loc-o).length,2)) if ok else None
if args.pick:
 # Name the object under normalised image points (u,v from top-left) of the final frame.
 s.frame_set(FRAMES-1 if args.pick_frame<0 else args.pick_frame);dg=VL.depsgraph;dg.update();tr,br,bl,tl=[cam.matrix_world@c for c in cam.data.view_frame(scene=s)]
 for pair in args.pick.split(';'):
  u,v=map(float,pair.split(','));p=tl.lerp(tr,u).lerp(bl.lerp(br,u),v);print('PICK',u,v,hit(cam.location.copy(),(p-cam.location).normalized(),500),flush=True)
if args.check:
 # Clearance: no camera move may cross a surface, and the camera should keep 1 m from everything but the floor below it.
 from mathutils import Vector as V
 dirs=[V(d).normalized() for d in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(1,1,0),(1,-1,0),(-1,1,0),(-1,-1,0),(1,0,1),(-1,0,1),(0,1,1),(0,-1,1))]
 bad=0
 for f in range(FRAMES-1):
  a,b=frames[f][0],frames[f+1][0];seg=b-a
  if seg.length>1e-4:
   h=hit(a,seg.normalized(),seg.length)
   if h:print('CROSS',f,h,flush=True);bad+=1
  near=min(((hit(a,d,1.0) or ('',9))+(tuple(d),)) for d in dirs)
  if near[1]<1.0:print('NEAR',f,[round(x,1) for x in a],near[0],near[1],flush=True);bad+=1
  down=hit(a,V((0,0,-1)),3.0)
  if down and down[1]<1.2:print('LOW',f,down,flush=True);bad+=1
 print('CHECK done issues',bad,flush=True)
if args.probe:
 d=OUTD/'probe';d.mkdir(parents=True,exist_ok=True);s.render.image_settings.file_format='JPEG'
 for f in [int(x) for x in args.probe.split(',')]:
  s.frame_set(f);s.render.filepath=str(d/f'{f:04d}.jpg');print('PROBE',f,flush=True);bpy.ops.render.render(write_still=True)
if args.render:
 d=OUTD/args.dir;d.mkdir(parents=True,exist_ok=True);end=FRAMES-1 if args.end<0 else args.end
 for f in range(args.start,end+1):
  target=d/f'{f:04d}.png'
  if target.exists():continue
  s.frame_set(f);s.render.filepath=str(target);bpy.ops.render.render(write_still=True);print('FRAME',f,flush=True)
if args.stills:
 # Rest frames for the web page: the journey's first and last frame, sharper and cleaner than the video.
 d=OUT/'stills';d.mkdir(parents=True,exist_ok=True);s.render.use_motion_blur=False;s.cycles.adaptive_threshold=.012
 for f,name in (((FRAMES-1,args.dest),) if args.interior_only else ((0,'overview'),(FRAMES-1,args.dest))):
  s.frame_set(f);s.render.filepath=str(d/(name+'.png'));bpy.ops.render.render(write_still=True);print('STILL',name,flush=True)
