"""Quit an owned background Blender with an active M33 worker tree."""
from pathlib import Path
import json
import re
import sys
import time
import bpy

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/colour-2d'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import jobs
viewer.register()
scene=bpy.context.scene
scene.frelled.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
scene.frelled.data_min=.00314159; scene.frelled.data_max=1.; scene.frelled.log_scale=True
jobs.start_job(scene,'export')
job=jobs.active
assert job['process'] is not None
deadline=time.monotonic()+15
while True:
    text=(job['directory']/'worker.log').read_text(errors='replace')
    match=re.search(r'Worker PIDs: (\d+), (\d+)',text)
    if match: break
    assert time.monotonic()<deadline
    time.sleep(.005)
(OUT/'shutdown-pids.json').write_text(json.dumps(dict(
    coordinator=job['process'].pid,workers=[int(match[1]),int(match[2])],directory=str(job['directory']))))
bpy.ops.wm.quit_blender()
