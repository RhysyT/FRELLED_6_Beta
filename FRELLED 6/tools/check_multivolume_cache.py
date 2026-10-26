"""Import-only, duplicate-source ownership, common coverage and failure cases."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
import sys,json,time,copy,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=check_work('viewer-checks/multi-volume-implementation')
import viewer
from viewer import volumes,modes,jobs,geometry
viewer.register();check_setup_project();bpy.ops.wm.open_mainfile(filepath=str(OUT/'multiple.blend'),use_scripts=False)
scene=bpy.context.scene;p=scene.frelled;modes.reopen(scene);jobs.CACHE_ROOT=OUT/'cache'
def finish():
    while jobs.active or modes.active_build:jobs.poll_job();modes.poll()
def counts():return {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','node_groups','images')}
def scalar_count():return sum(im.get('frelled_owner') in {v['source_token'] for v in volumes.entries(scene)} for im in bpy.data.images)
checks={};original_launch=jobs.launch
def forbidden(*args,**kwargs):raise AssertionError('import-only unexpectedly launched a worker')
jobs.launch=forbidden
try:
    modes.request_mode(scene,'3D');finish()
    ai=next(i for i,v in enumerate(volumes.entries(scene)) if v['name']=='A.fits');volumes.select(scene,ai)
    for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,False)
    source=p.filepath;images=scalar_count()
    for target in range(3,9):
        jobs.start_job(scene,'export',volume_action='add',source=source);finish()
        assert len(volumes.entries(scene))==target,p.status
        assert scalar_count()==images
    checks['eight_entries_import_only_shared_scalar_images']=True
    assert len({v['source_token'] for v in volumes.entries(scene)})==2
    p.opacity=.41;appearance=modes.snapshot(scene);old=scene['frelled_dataset'];resources=counts()
    # Existing sparse cache cannot invent omitted slices.
    p.sparse_factor=0
    try:jobs.start_job(scene,'export',volume_action='add',source=source)
    except ValueError:pass
    finish();assert scene['frelled_dataset']==old and counts()==resources
    p.sparse_factor=2
    checks['insufficient_sparse_coverage_retains_view']=True
    # A loaded common grid can be reduced using existing images for every source.
    p.import_xz=False;p.import_zy=False
    jobs.start_job(scene,'export');finish();assert set(modes.manifest(scene)['projections'])=={'XY'},p.status
    assert all(set(v['manifest']['projections'])=={'XY'} for v in volumes.entries(scene))
    modes.request_mode(scene,'2D');finish()
    assert all(c['projection']=='XY' for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset'])
    assert all(len(c.objects[0].data.polygons)==8 for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset'] and c.get('frelled_mode')=='2D')
    checks['common_projection_change_and_lazy_subset']=True
    # Delete one duplicate entry; its source images are still needed by others.
    volumes.structural(scene,'remove');finish();assert len(volumes.entries(scene))==7 and scalar_count()==images
    checks['duplicate_removal_preserves_shared_images']=True
    # Cancellation before the first yield allocates no resources.
    old=scene['frelled_dataset'];resources=counts()
    jobs.start_job(scene,'export',volume_action='add',source=source);jobs.cancel_job()
    assert scene['frelled_dataset']==old and counts()==resources
    # Construction failure after image/material allocation cleans only staging.
    original_material=geometry.material;calls=[0]
    def broken(*args,**kwargs):
        calls[0]+=1
        if calls[0]==3:raise RuntimeError('injected material failure')
        return original_material(*args,**kwargs)
    geometry.material=broken
    jobs.start_job(scene,'export',volume_action='add',source=source);finish();geometry.material=original_material
    assert scene['frelled_dataset']==old and counts()==resources
    checks['prestart_cancel_and_construction_failure']=True
    # Missing 2D frame hides the complete overlay and recovers after restoration.
    scene.frame_set(2)
    v=volumes.entries(scene)[0];path=Path(v['manifest']['projections']['XY'][0]);held=path.with_suffix('.held')
    # This assembly contains only 2D. Remove the unbound frame's cached buffer
    # to simulate a genuinely unavailable image, not a usable in-memory copy.
    removed=0
    for im in list(bpy.data.images):
        if im.get('frelled_owner')==v['source_token'] and Path(bpy.path.abspath(im.filepath))==path:
            assert im.users==int(im.use_fake_user)
            bpy.data.images.remove(im)
            removed+=1
    assert removed==1
    path.rename(held)
    try:
        geometry.clear_image_lookup(v['source_token']);scene.frame_set(1)
        assert scene.get('frelled_slice_error')
    finally:held.rename(path)
    modes.sync_slice(scene);assert not scene.get('frelled_slice_error')
    checks['missing_frame_recovery']=True
    checks['complete']=True
except Exception:
    checks['error']=traceback.format_exc();raise
finally:
    jobs.launch=original_launch;(OUT/'cache-lifecycle.json').write_text(json.dumps(checks,indent=2));print(checks,flush=True)
