"""CPU-count boundaries and real automatic-worker M33 export/cancellation."""
from pathlib import Path
import json
import re
import sys
import time
from unittest.mock import patch
import bpy
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/auto-workers'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT))
import viewer
from viewer import jobs,cache,worker_config as config
from viewer.fits_data import select_cube,scale_cube
viewer.register()
checks={}
for available,expected in [(1,1),(2,1),(3,1),(4,2),(8,6),(12,10)]:
    with patch.object(config.os,'process_cpu_count',return_value=available):
        assert config.default_workers()==expected
        assert config.worker_count({})==expected
        assert config.process_limit(dict(operation='export'))==(1 if expected==1 else expected+1)
        assert config.process_limit(dict(operation='levels'))==1
        checks[str(available)]=expected
with patch.object(config.os,'process_cpu_count',return_value=None), patch.object(config.os,'cpu_count',return_value=None):
    assert config.default_workers()==1
for invalid in (0,-1,True,1.5,'2'):
    try: config.worker_count(dict(workers=invalid))
    except ValueError: pass
    else: raise AssertionError(invalid)
assert config.worker_count(dict(workers=1))==1
scene=bpy.context.scene
scene.frelled.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
scene.frelled.data_min=.001;scene.frelled.data_max=1.;scene.frelled.log_scale=True
original=cache.find
try:
    cache.find=lambda *args:None
    jobs.start_job(scene,'export')
finally:
    cache.find=original
job=jobs.active
requested=job['request']['workers']
assert requested==config.default_workers()
deadline=time.monotonic()+60
while jobs.active:
    assert time.monotonic()<deadline
    jobs.poll_job();time.sleep(.01)
assert not scene.frelled.status.startswith('Error'),scene.frelled.status
text=(job['directory']/'worker.log').read_text()
match=re.search(r'Worker PIDs: (.*)',text)
assert (len(match[1].split(',')) if match else 1)==requested
manifest=json.loads(scene['frelled_manifest'])
data,_=select_cube(manifest['source'])
settings=manifest['settings']
# Use the exact stored RNA range: .001 is rounded by Blender's FloatProperty.
expected=scale_cube(data,settings['low'],settings['high'],settings['log'])
count=0
for projection,paths in manifest['projections'].items():
    axis={'XY':0,'XZ':1,'ZY':2}[projection]
    for i,path in enumerate(paths):
        with Image.open(path) as a:
            assert np.array_equal(np.asarray(a),np.flipud(np.take(expected,i,axis=axis))),path
        count+=1
assert count==650
token=scene['frelled_dataset']
scene.frelled.data_min=.00112345
jobs.start_job(scene,'export'); job=jobs.active; tree=job['tree']
deadline=time.monotonic()+20
while requested>1 and 'Worker PIDs:' not in (job['directory']/'worker.log').read_text(errors='replace'):
    assert time.monotonic()<deadline
    time.sleep(.01)
tree.stop()
assert tree.counts()[0]==0
jobs.cancel_job()
assert scene['frelled_dataset']==token and not jobs.active
assert not (job['directory']/'scalar-working.npy').exists()
(OUT/'checks.json').write_text(json.dumps(dict(boundaries=checks,
    available_cpus=config.os.process_cpu_count(),workers=requested,exact_m33_slices=count,
    cancel_no_surviving_children=True),indent=2))
print('AUTO_WORKER_CHECKS_PASSED',requested,flush=True)
