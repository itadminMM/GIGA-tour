"""Export rendered rest-frame stills as web JPEGs: blender -b --factory-startup -P export_stills.py -- <stills dir> <assets dir>
Every <name>.png in the stills folder becomes <name>-2560.jpg and <name>-1280.jpg (overview plus one interior per destination)."""
import bpy,sys
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];src=Path(a[0]);out=Path(a[1]);out.mkdir(parents=True,exist_ok=True)
for png in sorted(src.glob('*.png')):
 for w in (2560,1280):
  im=bpy.data.images.load(str(png))
  if im.size[0]!=w:im.scale(w,round(w*im.size[1]/im.size[0]))
  im.file_format='JPEG';target=out/f'{png.stem}-{w}.jpg';im.save(filepath=str(target),quality=86)
  bpy.data.images.remove(im);print('STILL',target,flush=True)
