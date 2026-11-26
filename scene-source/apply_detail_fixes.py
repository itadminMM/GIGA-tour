"""Apply lighting_pass.py and detail_fixes.py to an existing Giga_Mines_Refining_Journey_v9.blend in place (build_v9.py runs them for fresh builds)."""
import bpy
from pathlib import Path
here=Path(__file__).resolve().parent
for step in ('lighting_pass.py','detail_fixes.py'):exec((here/step).read_text(),{'bpy':bpy,'__file__':str(here/step)})
bpy.ops.wm.save_mainfile(compress=False);print('SAVED',flush=True)
