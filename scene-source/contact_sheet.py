"""Tile images into one contact sheet: blender -b -P contact_sheet.py -- out.jpg cols scale img1 img2 ..."""
import bpy,sys,numpy as np
a=sys.argv[sys.argv.index('--')+1:];out,cols,scale,files=a[0],int(a[1]),float(a[2]),a[3:]
tiles=[]
for f in files:
 im=bpy.data.images.load(f);w,h=im.size;px=np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)
 step=max(1,round(1/scale));tiles.append(px[::step,::step]);bpy.data.images.remove(im)
th=max(t.shape[0] for t in tiles);tw=max(t.shape[1] for t in tiles);rows=(len(tiles)+cols-1)//cols
sheet=np.ones((rows*(th+4),cols*(tw+4),4),dtype=np.float32)*.1;sheet[...,3]=1
for i,t in enumerate(tiles):
 r,c=divmod(i,cols);y=(rows-1-r)*(th+4);sheet[y:y+t.shape[0],c*(tw+4):c*(tw+4)+t.shape[1]]=t
img=bpy.data.images.new('sheet',sheet.shape[1],sheet.shape[0]);img.pixels=sheet.ravel()
img.filepath_raw=out;img.file_format='JPEG';img.save()
print('SHEET',out)
