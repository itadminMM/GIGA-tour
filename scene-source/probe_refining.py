"""Quick low-resolution probes of the refining hall from the existing v8 cameras."""
import bpy,sys
from pathlib import Path
out=Path(__file__).resolve().parent/'probes';out.mkdir(exist_ok=True)
s=bpy.context.scene;s.frame_set(1)
for l in s.view_layers:l.use='Complete' in l.name
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True;s.render.use_persistent_data=True
try:
 p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.get_devices()
 for d in p.devices:d.use=d.type=='OPTIX'
 if any(d.use for d in p.devices):s.cycles.device='GPU'
except Exception as e:print('GPU',e)
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.film_transparent=False
s.render.image_settings.file_format='JPEG';s.view_settings.view_transform='AgX';s.view_settings.exposure=-.65
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
names=args or ['05 | Chemical Processing entrance interior','06 REFINING | operational equipment','07 REFINING | filter press cycle','05 | Chemical Processing roof overview','00 | Campus overview','V7 | Entrance and laboratories']
for i,n in enumerate(names):
 cam=bpy.data.objects.get(n)
 if not cam:print('MISSING',n);continue
 s.camera=cam;s.render.filepath=str(out/f'{i:02d}.jpg');print('PROBE',i,n,flush=True);bpy.ops.render.render(write_still=True)
