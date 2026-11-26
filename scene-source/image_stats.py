"""Brightness statistics of images: blender -b --factory-startup -P image_stats.py -- img1 img2 ...
Prints mean luminance (0-255), the share of near-black pixels and of clipped highlights, and a shadow-contrast figure
(spread between the 10th and 90th luminance percentiles), to judge exposure and how much shadow a frame has."""
import bpy,sys,numpy as np
for f in sys.argv[sys.argv.index('--')+1:]:
 im=bpy.data.images.load(f);w,h=im.size;px=np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)[::4,::4,:3]
 y=(px@np.array([.2126,.7152,.0722],dtype=np.float32))*255
 p10,p50,p90=np.percentile(y,[10,50,90])
 print(f'STATS {f.split("/")[-1]:24s} mean {y.mean():6.1f}  median {p50:6.1f}  dark<20 {100*(y<20).mean():5.1f}%  clipped>245 {100*(y>245).mean():5.1f}%  p90-p10 {p90-p10:6.1f}',flush=True)
 bpy.data.images.remove(im)
