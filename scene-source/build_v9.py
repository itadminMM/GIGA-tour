"""Apply the realism pass to the v8 file and save the journey source file (v8 itself is left untouched)."""
import bpy
from pathlib import Path
here=Path(__file__).resolve().parent
s=bpy.context.scene;s.frame_set(1)
for l in s.view_layers:l.use='Complete' in l.name
for step in ('refining_pass.py','review_fixes.py','review_fixes_2.py','campus_fixes.py','interior_fixes.py','lighting_pass.py','detail_fixes.py','scale_fixes.py','signage_fixes.py','realism_fixes.py','warehouse_fibc.py','fire_points.py','conveyor_detail.py','strict_review_fixes.py','strict_review_fixes_2.py','strict_review_fixes_3.py','client_changes_nov2.py','leaching_station.py','frame_fixes.py','road_fixes.py','real_forklift.py','junction_seam_fix.py','extraction_station.py'):exec((here/step).read_text(),{'bpy':bpy,'__file__':str(here/step)})
target=here.parent.parent/'factory'/'Giga_Mines_Refining_Journey_v9.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=False)
print('SAVED',target,flush=True)
