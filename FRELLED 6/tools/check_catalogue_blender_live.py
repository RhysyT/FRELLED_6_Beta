"""Tiny live preset download through Blender and the contained external worker."""
from pathlib import Path
import sys,time,json
import bpy,numpy as np
from astropy.io import fits
from astropy.wcs import WCS
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/advanced-catalogues/live-blender';OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import catalogue_queries as q,navigation,query_markers as markers,catalogue_results as r,catalogue_worker as worker
viewer.register();scene=bpy.context.scene;scene['frelled_viewer']=True
w=WCS(naxis=3);w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ'];w.wcs.cunit=['deg','deg','Hz']
w.wcs.crval=[23.4621,30.66,1.42e9];w.wcs.crpix=[20.5,16.5,1];w.wcs.cdelt=[-1/3600,1/3600,1e5]
h=w.to_header();h['RESTFRQ']=1.42e9;path=OUT/'small.fits';fits.writeto(path,np.zeros((3,32,40),dtype='f4'),h,overwrite=True)
scene.frelled_analysis.filepath=str(path);scene.cursor.location=navigation.to_world(scene,[20,16,1])
scene.frelled_queries.fov=2;scene.frelled_queries.fov_units='ARCMIN'
p=scene.frelled_catalogues;p.preset='RC3';checks={}
def run(action,limit=180):
    result=bpy.ops.frelled.catalogue_action(action=action);assert result=={'FINISHED'},(action,p.status)
    deadline=time.monotonic()+limit
    while q.active and time.monotonic()<deadline:time.sleep(.1);q.poll()
    if q.active:q.cancel();raise AssertionError(action+' timed out')
    assert 'not updated' not in p.status,(action,p.status)
run('PRESET');assert p.mapping_confirmed and p.map_ra_unit=='deg';checks['live_metadata_preset']=True
run('DOWNLOAD');assert len(p.sessions)==1;checks['live_worker_download']=True
session=p.sessions[0];raw=r.load_table(Path(session.manifest).with_name('table.vot'));assert 0<len(raw)<=3
run('PREVIEW');assert session.visible==len(raw);checks['live_preview_identity']=True
run('APPLY');objects=[ob for c in markers.collections(scene) for ob in c.objects if ob.get('frelled_query_marker')]
assert len(objects)==session.visible;checks['live_marker_commit']=True
requests=list((ROOT/'work/query-results').glob('job-*/request.json'))
count=len(requests);p.friendly_value='1';q.add_rule(p,column='BT',op='KNOWN');run('PREVIEW')
latest=max((ROOT/'work/query-results').glob('job-*/request.json'),key=lambda f:f.stat().st_mtime_ns)
assert json.loads(latest.read_text())['action']=='EVALUATE';checks['postfilter_uses_cache']=True
request=q.evaluation_request(bpy.context,html=True);answer=worker.evaluate(OUT,request);report=answer['reports'][0]
assert r.load_table(Path(report['html']).parent/'filtered.vot')['PGC'].tolist()==raw['PGC'].tolist();checks['html_matches_download']=True
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'live.blend'));bpy.ops.wm.open_mainfile(filepath=str(OUT/'live.blend'))
assert len(bpy.context.scene.frelled_catalogues.sessions)==1;checks['live_save_reopen']=True
r.write_json(OUT/'checks.json',dict(checks=checks,count=len(checks),rows=len(raw),last_local_request=str(latest)))
print('ADVANCED_LIVE_BLENDER',len(checks),'checks passed',len(raw),'rows',flush=True)
viewer.unregister()
