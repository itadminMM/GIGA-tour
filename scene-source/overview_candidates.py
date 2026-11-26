"""Where the six building labels land for candidate overview cameras (no rendering).
blender -b <v9.blend> -P overview_candidates.py"""
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene;s.render.resolution_x=1920;s.render.resolution_y=1080
HOT={'research':(110,-100,12),'quality':(110,-28,12),'people':(35,-155,22),'mechanical':(-80,20,21),'chemical':(80,118,27.5),'warehouse':(-82,-100,17)}
CANDIDATES=[
 ('A',(260,-430,300),(-5,20,0),30),
 ('B',(200,-470,260),(-10,30,0),28),
 ('C',(330,-380,330),(0,20,0),32),
 ('D',(240,-400,250),(-10,10,0),28),
 ('E',(150,-480,300),(-15,20,0),30),
]
cd=bpy.data.cameras.new('cand');cd.sensor_fit='HORIZONTAL';cd.sensor_width=36;cam=bpy.data.objects.new('cand',cd);s.collection.objects.link(cam);s.camera=cam
for name,p,t,lens in CANDIDATES:
 cam.location=p;cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();cd.lens=lens;bpy.context.view_layer.update()
 pts={k:world_to_camera_view(s,cam,Vector(v)) for k,v in HOT.items()}
 ok=all(.08<q.x<.92 and .1<(1-q.y)<.86 for q in pts.values())
 gaps=min(((pts[a].x-pts[b].x)**2*3.16+((pts[a].y-pts[b].y))**2)**.5 for a in pts for b in pts if a<b)
 print('CAND',name,'all-in' if ok else 'OUT','min-gap',round(gaps,3),' '.join(f'{k}:{q.x:.2f},{1-q.y:.2f}' for k,q in pts.items()),flush=True)
