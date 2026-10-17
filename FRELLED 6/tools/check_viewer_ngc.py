"""One ordinary NGC2903 smoke import; no timing/FPS benchmark."""
from pathlib import Path
import json
import sys
import time
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import viewer
viewer.register()
scene=bpy.context.scene
scene['frelled_viewer']=True
p=scene.frelled
p.filepath=str(ROOT.parent/'NGC2903_CO_21_p2_SN.fits')
p.data_min=1;p.data_max=5;p.log_scale=False
viewer.jobs.start_job(scene,'export')
deadline=time.monotonic()+360
while viewer.jobs.active and time.monotonic()<deadline:
    viewer.jobs.poll_job()
    time.sleep(.01)
assert viewer.jobs.active is None,p.status
assert scene.get('frelled_dataset'),p.status
objects=[o for o in scene.objects if o.get('frelled_owner')==scene['frelled_dataset']]
assert len(objects)==3 and sum(len(o.data.polygons) for o in objects)==2139
(ROOT/'work/viewer-checks/ngc-smoke.json').write_text(json.dumps(dict(success=True,objects=3,slices=2139,
    status=p.status,manifest=json.loads(scene['frelled_manifest'])),indent=2))
print('NGC_VIEWER_SMOKE_OK')
