"""Apply realism_fixes.py to an existing Giga_Mines_Refining_Journey_v9.blend in place (build_v9.py runs it for fresh builds)."""
import bpy
from pathlib import Path
here=Path(__file__).resolve().parent
exec((here/'realism_fixes.py').read_text(),{'bpy':bpy,'__file__':str(here/'realism_fixes.py')})
bpy.ops.wm.save_mainfile(compress=False);print('SAVED',flush=True)
