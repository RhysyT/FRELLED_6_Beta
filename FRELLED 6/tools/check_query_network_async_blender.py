"""Live NED async worker import and cancellation in an isolated Blender scene."""
from pathlib import Path
import json
import sys
import time
from urllib.error import HTTPError
import bpy
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/query-network'; OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import query_import,query_markers,query_transport
viewer.register(); scene=bpy.context.scene; scene['frelled_viewer']=True
w=WCS(naxis=3); w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ']; w.wcs.cunit=['deg','deg','Hz']
w.wcs.crval=[192.099625,8.4874083,1.42e9/1.00337]; w.wcs.crpix=[20.5,16.5,2]; w.wcs.cdelt=[-1/3600,1/3600,1e5]
header=w.to_header(); header['RESTFRQ']=1.42e9
path=OUT/'async-small.fits'; fits.writeto(path,np.zeros((3,32,40),dtype='f4'),header,overwrite=True)
scene.frelled_analysis.filepath=str(path)
field=dict(ra=192.099625,dec=8.4874083,radius=1.1,redshift_range=[.0033,.00345])
settings=dict(object_provider='NED',types=['NED:G'],redshifts_only=True,in_range=True)
started=time.monotonic(); query_import.start(bpy.context,[(None,None,field)],settings)
first_directory=query_import.active['directory']
while query_import.active and time.monotonic()-started<240:
    time.sleep(.1); query_import.poll(); query_import.cleanup_poll()
assert query_import.active is None,'async test worker exceeded four minutes'
assert scene.frelled_queries.status.startswith('Imported '),scene.frelled_queries.status
prior=query_markers.collections(scene)
assert any('4698' in ob.get('frelled_query_name','') for coll in prior for ob in coll.objects)
report=dict(import_status=scene.frelled_queries.status,elapsed_s=round(time.monotonic()-started,3),
    worker_directory=str(first_directory))
print('ASYNC_IMPORT_OK',json.dumps(report),flush=True)
assert not (first_directory/'tap-job.json').exists(),'completed remote job was not cleaned'
query_import.start(bpy.context,[(None,None,field)],settings)
second_directory=query_import.active['directory']; deadline=time.monotonic()+90; url=None
while query_import.active and time.monotonic()<deadline:
    state=second_directory/'tap-job.json'
    if state.exists():
        try: url=json.loads(state.read_text())['url']
        except (ValueError,OSError): pass
        if url: break
    time.sleep(.01)
assert url,'no active remote TAP job to cancel'
process=query_import.active['process']; query_import.cancel()
deadline=time.monotonic()+40
while query_import.cleanup_jobs and time.monotonic()<deadline:
    time.sleep(.1); query_import.cleanup_poll()
assert process.poll() is not None and not query_import.cleanup_jobs
assert query_markers.collections(scene)==prior
assert not (second_directory/'tap-job.json').exists(),'remote cleanup helper did not finish'
try:
    query_transport.request(url,attempts=1,max_body=65536)
except HTTPError as exc:
    assert exc.code==404,exc
else: raise AssertionError('cancelled NED job still exists')
report.update(cancel_preserved_markers=True,remote_cancel_verified_404=True,cancel_directory=str(second_directory))
(OUT/'async-blender.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('QUERY_NETWORK_ASYNC_BLENDER',json.dumps(report),flush=True)
