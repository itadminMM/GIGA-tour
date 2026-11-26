import bpy,json,collections
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene;s.frame_set(1)
for l in s.view_layers:l.use='Complete' in l.name
bpy.context.view_layer.update()
info={'collections':[],'cameras':[],'objects':[]}
for c in bpy.data.collections:
 info['collections'].append([c.name,len(c.objects),c.hide_render])
for o in s.objects:
 if o.type=='CAMERA':info['cameras'].append({'name':o.name,'p':list(o.matrix_world.translation),'rot':list(o.matrix_world.to_quaternion()),'lens':o.data.lens})
 if o.type in {'MESH','CURVE','FONT','EMPTY'} and not o.hide_render:
  p=sum((o.matrix_world@Vector(v) for v in o.bound_box),Vector())/8 if o.type!='EMPTY' else o.matrix_world.translation
  info['objects'].append({'n':o.name,'t':o.type,'p':list(p),'d':list(o.dimensions),'c':[c.name for c in o.users_collection],'v':len(o.data.vertices) if o.type=='MESH' else 0,'hidden':o.hide_get(),'instance':o.instance_collection.name if o.instance_collection else None})
Path(__file__).resolve().with_name('inventory.json').write_text(json.dumps(info))
print('INVENTORY',len(info['objects']),len(info['collections']),flush=True)
