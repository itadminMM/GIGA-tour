"""Render probe views from explicit camera positions.

Usage: blender -b <blend> -P probe_views.py -- views.json
views.json: [{"name":"x","p":[x,y,z],"t":[x,y,z],"lens":24}, ...]
"""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
here=Path(__file__).resolve().parent;out=here/'probes';out.mkdir(exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:]
views=json.loads(Path(args[0]).read_text())
pre=args[1] if len(args)>1 else None
s=bpy.context.scene;s.frame_set(1)
for l in s.view_layers:l.use='Complete' in l.name
if pre:exec(Path(pre).read_text(),{'bpy':bpy,'__file__':pre})
s.render.engine='CYCLES';s.cycles.samples=int(views[0].get('samples',24)) if views else 24;s.cycles.use_denoising=True;s.render.use_persistent_data=True
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
for d in p.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU'
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG'
cam_data=bpy.data.cameras.new('Probe');cam=bpy.data.objects.new('Probe camera',cam_data);s.collection.objects.link(cam)
cam_data.clip_start=.05;cam_data.clip_end=5000
for v in views:
 cam.location=Vector(v['p']);cam.rotation_euler=(Vector(v['t'])-Vector(v['p'])).to_track_quat('-Z','Y').to_euler()
 cam_data.lens=v.get('lens',24);s.camera=cam
 if 'exposure' in v:s.view_settings.exposure=v['exposure']
 s.render.resolution_x=v.get('width',960);s.render.resolution_y=round(s.render.resolution_x*9/16)
 s.render.filepath=str(out/(v['name']+'.jpg'));print('PROBE',v['name'],flush=True);bpy.ops.render.render(write_still=True)
