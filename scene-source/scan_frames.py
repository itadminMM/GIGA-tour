"""Flash/jump scan of rendered journey frames: blender -b --factory-startup -P scan_frames.py -- <frames dir>

Prints mean brightness per frame and the mean change between consecutive frames (0-255), and flags any change
more than 2.5x the local median, which is what a camera passing through a wall or a black frame looks like.
"""
import bpy,sys,numpy as np
from pathlib import Path
d=Path(sys.argv[sys.argv.index('--')+1]);files=sorted(d.glob('*.png'))
prev=None;bright=[];change=[]
for f in files:
 im=bpy.data.images.load(str(f));w,h=im.size;px=np.array(im.pixels[:],dtype=np.float32).reshape(h,w,4)[::8,::8,:3]*255;bpy.data.images.remove(im)
 bright.append(float(px.mean()));change.append(float(np.abs(px-prev).mean()) if prev is not None else 0.0);prev=px
flags=[]
for i in range(1,len(change)):
 window=sorted(change[max(1,i-8):i+9]);med=window[len(window)//2] or 1
 if change[i]>2.5*med and change[i]>8:flags.append((i,round(change[i],1),round(med,1)))
print('SCAN frames',len(files),'brightness min/max',round(min(bright),1),round(max(bright),1),'max change',round(max(change),1),'at',change.index(max(change)))
print('SCAN brightness every 16:',[round(b) for b in bright[::16]])
print('SCAN change every 8:',[round(c,1) for c in change[::8]])
print('SCAN flags',flags or 'none')
