"""Crop a region of an image for close inspection: blender -b --factory-startup -P crop.py -- in.jpg out.jpg x0 y0 x1 y1 [scale]
Coordinates are pixels from the top-left of the input image."""
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index('--')+1:];src,dst=a[0],a[1];x0,y0,x1,y1=map(int,a[2:6]);k=float(a[6]) if len(a)>6 else 1
im=bpy.data.images.load(src);w,h=im.size;px=np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)
crop=px[h-y1:h-y0,x0:x1]
if k!=1:
 ys=(np.arange(int(crop.shape[0]*k))/k).astype(int);xs=(np.arange(int(crop.shape[1]*k))/k).astype(int);crop=crop[ys][:,xs]
out=bpy.data.images.new('crop',crop.shape[1],crop.shape[0]);out.pixels=crop.ravel();out.filepath_raw=dst;out.file_format='JPEG';out.save()
print('CROP',dst,crop.shape[1],crop.shape[0])
