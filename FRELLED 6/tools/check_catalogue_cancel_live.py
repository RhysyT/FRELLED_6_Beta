"""Bounded live cancellation of the contained advanced NED worker."""
from pathlib import Path
import sys,time,json
import bpy,numpy as np
from astropy.io import fits
from astropy.wcs import WCS
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/advanced-catalogues/cancel-live';OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import catalogue_queries as q,catalogue_services as s,query_import,navigation,catalogue_results as r
from urllib.error import HTTPError
viewer.register();scene=bpy.context.scene;scene['frelled_viewer']=True
w=WCS(naxis=3);w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ'];w.wcs.cunit=['deg','deg','Hz'];w.wcs.crval=[23.4621,30.66,1.42e9];w.wcs.crpix=[20.5,16.5,1];w.wcs.cdelt=[-1/3600,1/3600,1e5]
h=w.to_header();h['RESTFRQ']=1.42e9;path=OUT/'small.fits';fits.writeto(path,np.zeros((3,32,40),dtype='f4'),h,overwrite=True)
scene.frelled_analysis.filepath=str(path);scene.cursor.location=navigation.to_world(scene,[20,16,1]);scene.frelled_queries.fov=2;scene.frelled_queries.fov_units='ARCMIN'
p=scene.frelled_catalogues;p.provider='NED';p.table_name='objdir';p.schema_key='NED|objdir'
metadata=s.discover('NED',OUT,table_name='objdir');q.set_columns(p,metadata['columns']);q.set_mapping(p,s.PRESETS['NED']['mapping']);p.mapping_confirmed=True
bpy.ops.frelled.catalogue_action(action='DOWNLOAD');job=q.active;tap=job['directory']/'tap-job.json';deadline=time.monotonic()+45
while not tap.is_file() and time.monotonic()<deadline:time.sleep(.02)
assert tap.is_file(),'No remote job state was recorded'
remote=json.loads(tap.read_text());q.cancel()
assert q.active is None and not p.sessions,'Cancellation committed a new result'
deadline=time.monotonic()+35
while query_import.cleanup_jobs and time.monotonic()<deadline:query_import.cleanup_poll();time.sleep(.1)
assert not query_import.cleanup_jobs,'Cleanup did not finish'
assert not tap.is_file(),(job['directory']/'cleanup.log').read_text()
try:s.query_transport.request(remote['url']+'/phase',attempts=1,timeout=10)
except HTTPError as exc:assert exc.code in (404,410)
else:raise AssertionError('Remote job remains available')
r.write_json(OUT/'checks.json',dict(local_worker_stopped=True,previous_results_retained=True,remote_job_deleted=True,url=remote['url']))
print('ADVANCED_CANCEL_LIVE 3 checks passed',flush=True);viewer.unregister()
