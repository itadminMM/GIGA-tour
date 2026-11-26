"""Encode the rendered journey frames into the web videos with Blender's built-in FFmpeg.

blender -b --factory-startup -P encode.py -- <frames dir> <output dir> [name prefix]
Writes <prefix>-enter-1080.mp4, <prefix>-enter-720.mp4 and the reversed <prefix>-exit-1080.mp4, <prefix>-exit-720.mp4.
The frames are already tone-mapped, so the sequencer uses a plain sRGB 'Standard' view to avoid grading them twice.
"""
import bpy,sys
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];frames=Path(a[0]);out=Path(a[1]);out.mkdir(parents=True,exist_ok=True);prefix=(a[2]+'-') if len(a)>2 else ''
files=sorted(p.name for p in frames.glob('*.png'))
s=bpy.context.scene;s.render.fps=24;s.frame_start=1;s.frame_end=len(files)
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
ed=s.sequence_editor_create()
coll=ed.strips if hasattr(ed,'strips') else ed.sequences
strip=coll.new_image(name='journey',filepath=str(frames/files[0]),channel=1,frame_start=1)
for f in files[1:]:strip.elements.append(f)
strip.frame_final_duration=len(files)
im=s.render.image_settings
if hasattr(im,'media_type'):im.media_type='VIDEO'
im.file_format='FFMPEG'
ff=s.render.ffmpeg;ff.format='MPEG4';ff.codec='H264';ff.gopsize=12;ff.use_max_b_frames=False;ff.audio_codec='NONE'
ff.constant_rate_factor='HIGH';ff.ffmpeg_preset='BEST'
for reverse,name in ((False,'enter'),(True,'exit')):
 strip.use_reverse_frames=reverse
 for h in (1080,720):
  s.render.resolution_x=round(h*16/9);s.render.resolution_y=h;s.render.resolution_percentage=100
  strip.transform.scale_x=strip.transform.scale_y=h/1080
  s.render.filepath=str(out/f'{prefix}{name}-{h}.mp4')
  bpy.ops.render.render(animation=True)
  print('ENCODED',s.render.filepath,flush=True)
