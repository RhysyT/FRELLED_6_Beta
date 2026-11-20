"""Run the handover check with native console streams, then close our window."""
import os
from pathlib import Path
import runpy
import traceback
import bpy
try:
    runpy.run_path(str(Path(__file__).with_name('check_lookup_followup.py')),run_name='__main__')
except BaseException:
    target=Path(os.environ['FRELLED_WORK_DIR']);target.mkdir(parents=True,exist_ok=True)
    (target/'native-failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
def finish():
    bpy.ops.wm.quit_blender()
    return None
bpy.app.timers.register(finish,first_interval=.5)
