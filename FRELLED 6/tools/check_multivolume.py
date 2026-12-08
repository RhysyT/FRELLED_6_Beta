"""Production multi-volume lifecycle checks using tiny real FITS exports."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import sys,json,time,copy,traceback
import numpy as np
from astropy.io import fits
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/multi-volume-implementation');OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import jobs,modes,geometry,volumes,cache
viewer.register();check_setup_project();scene=bpy.context.scene;scene['frelled_viewer']=True;p=scene.frelled
jobs.CACHE_ROOT=OUT/'cache'
scene.frelled_encoding.renderer='EEVEE';p.blink_mode=False
for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,True);setattr(p,'import_'+axis,True)
p.data_min=0;p.data_max=1
z,y,x=np.mgrid[:5,:7,:9];a=np.exp(-((x-4)**2+(y-3)**2+(z-2)**2)/7).astype('f4');b=np.flip(a,axis=2).copy()*.8
for name,data in [('A',a),('B',b),('bad',np.zeros((4,7,9),dtype='f4'))]:
    path=OUT/(name+'.fits')
    if not path.exists():fits.writeto(path,data)
def finish():
    limit=time.monotonic()+120
    while jobs.active or modes.active_build:
        assert time.monotonic()<limit,'operation timeout'
        jobs.poll_job();modes.poll();time.sleep(.002)
def counts():return {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','node_groups','images','collections')}
def owned():return [c for c in scene.collection.children if c.get('frelled_owner')==scene.get('frelled_dataset')]
checks={}
try:
    p.spectral_stretch=4.5
    p.filepath=str(OUT/'A.fits');p.sparse_factor=2;jobs.start_job(scene,'export');finish();assert len(volumes.entries(scene))==1,p.status
    assert modes.manifest(scene)['indices']=={'XY':[0,2,4],'XZ':[0,2,4,6],'ZY':[0,2,4,6,8]}
    checks['fixture_retains_sparse_coverage']=True
    assert abs(p.spectral_stretch-9/5)<1e-6
    checks['first_export_import_stretch_to_cube']=True
    assert len(owned())==3
    p.velocity_enabled=True;p.scheme='hot';p.spectral_stretch=2.5
    p.data_min=-.2;p.data_max=1.3;p.log_scale=True
    jobs.start_job(scene,'export',volume_action='add',source=str(OUT/'B.fits'));finish()
    assert len(volumes.entries(scene))==2,p.status
    assert p.spectral_stretch==2.5 and p.filepath.endswith('B.fits')
    assert len(owned())==3
    assert all(len(c.objects)==1 and len(c.objects[0].data.polygons)==len(modes.manifest(scene)['indices'][c['projection']])*2 for c in owned())
    checks['add_aligned_mixed_encodings']=True
    ids=[v['id'] for v in volumes.entries(scene)];source_tokens=[v['source_token'] for v in volumes.entries(scene)]
    for g in bpy.data.node_groups:
        if g.get('frelled_owner')==scene['frelled_dataset']:assert g.nodes['Display parameters 0'].image.pixels[13]==0
    volumes.select(scene,0);assert p.scheme=='hot' and p.velocity_enabled
    p.opacity=.23;p['live_low']=.12;p['live_high']=.8;geometry.set_appearance(scene)
    a3=modes.snapshot(scene)
    volumes.select(scene,1);p.scheme='viridis';p.independent_colours=True;p['colour_low']=.1;p['colour_high']=.9;geometry.set_appearance(scene);b3=modes.snapshot(scene)
    volumes.select(scene,0);assert modes.snapshot(scene)==a3
    checks['selection_independence']=True
    for c in owned():
        mesh=c.objects[0].data
        for reverse in (True,False,True,False):
            geometry.reverse_slots(mesh,reverse)
            keys=[(m['slice_index'],m['frelled_volume_order']) for m in mesh.materials]
            assert keys==sorted(keys,key=lambda t:((-1 if reverse else 1)*t[0],-t[1]))
    checks['tie_stable_ordering']=True
    image_count=len(bpy.data.images);modes.request_mode(scene,'2D');finish();assert modes.ready(scene,'2D'),p.status
    assert len(owned())==6
    assert all(not g['frelled_opaque'] for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'])
    p.opacity=.6;p.scheme='cold';two=modes.snapshot(scene)
    for axis in modes.manifest(scene)['projections']:
        modes.project(scene,axis)
        for frame in (1,len(modes.manifest(scene)['indices'][axis])):
            scene.frame_set(frame);assert not scene.get('frelled_slice_error')
            coll=next(c for c in owned() if c.get('frelled_mode')=='2D' and c['projection']==axis);ob=coll.objects[0]
            index=modes.manifest(scene)['indices'][axis][frame-1]
            assert abs(ob.location[geometry.AXES[axis]]-index*(2.5 if axis=='XY' else 1))<1e-6
            assert len(ob.data.polygons)==2
            for mat in ob.data.materials:
                im=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
                assert im.filepath.endswith(f'{axis}_{index:05d}.png')
    assert len([im for im in bpy.data.images if im.get('frelled_owner') in source_tokens])==sum(len(v['manifest']['projections'][axis]) for v in volumes.entries(scene) for axis in modes.manifest(scene)['projections'])
    modes.request_mode(scene,'3D');finish();assert modes.snapshot(scene)==a3
    modes.request_mode(scene,'2D');finish();assert modes.snapshot(scene)==two
    checks['both_modes_sparse_playback_shared_images']=True
    old=scene['frelled_dataset'];resources=counts();snap=modes.snapshot(scene)
    volumes.structural(scene,'down');jobs.poll_job();jobs.cancel_job()
    assert scene['frelled_dataset']==old and counts()==resources and modes.snapshot(scene)==snap
    checks['cancel_staging']=True
    original=volumes.activate
    def fail(s):original(s);raise RuntimeError('injected activation failure')
    volumes.activate=fail;volumes.structural(scene,'down');finish();volumes.activate=original
    assert scene['frelled_dataset']==old and counts()==resources and modes.snapshot(scene)==snap
    checks['activation_rollback']=True
    volumes.structural(scene,'down');finish();assert [v['id'] for v in volumes.entries(scene)]==list(reversed(ids))
    assert volumes.active(scene)['id']==ids[0]
    checks['reorder']=True
    # Missing image in another volume must reject construction, never silently omit it.
    v=volumes.entries(scene)[0];missing=Path(v['manifest']['projections']['XY'][0]);temporary=missing.with_suffix('.held')
    missing.rename(temporary)
    try:
        try:volumes.structural(scene,'up');raise AssertionError('missing PNG accepted')
        except (ValueError,OSError):pass
    finally:temporary.rename(missing)
    checks['missing_source_image_rejected']=True
    old=scene['frelled_dataset'];resources=counts()
    try:jobs.start_job(scene,'export',volume_action='add',source=str(OUT/'bad.fits'));raise AssertionError('shape mismatch accepted')
    except ValueError:pass
    assert scene['frelled_dataset']==old and counts()==resources,p.status
    checks['alignment_rejected']=True
    # Save/reopen both modes and per-volume appearances, with packed controls.
    check_save(filepath=str(OUT/'multiple.blend'))
    saved_entries=copy.deepcopy(volumes.entries(scene));saved_id=scene.get('frelled_active_volume')
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'multiple.blend'),use_scripts=False)
    scene=bpy.context.scene;p=scene.frelled;modes.reopen(scene)
    assert volumes.entries(scene)==saved_entries and scene['frelled_active_volume']==saved_id
    assert p.spectral_stretch==2.5 and len(p.volume_items)==2
    assert all(g.nodes['Display parameters 0'].image.packed_file for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'])
    checks['save_reopen']=True
    volumes.select(scene,0);volumes.structural(scene,'remove');finish()
    assert len(volumes.entries(scene))==1 and volumes.active(scene)['id']==ids[0]
    assert all(g['frelled_opaque'] for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'] and g.get('frelled_mode')=='2D')
    assert not any(im.get('frelled_owner')==source_tokens[1] for im in bpy.data.images)
    checks['remove_restores_opaque_single']=True
    modes.request_mode(scene,'3D');finish();assert p.velocity_enabled
    volumes.visibility(scene,ids[0],False)
    assert all(c.hide_render for c in owned())
    volumes.visibility(scene,ids[0],True)
    checks['single_visibility_and_velocity_restored']=True
    old=scene['frelled_dataset'];resources=counts();snap=modes.snapshot(scene)
    for axis in ('xy','xz','zy'):setattr(p,'import_'+axis,False)
    jobs.start_job(scene,'export');finish();assert scene['frelled_dataset']==old and counts()==resources and modes.snapshot(scene)==snap
    checks['export_only_preserves']=True
    checks['complete']=True
except Exception:
    checks['error']=traceback.format_exc();raise
finally:
    (OUT/'lifecycle.json').write_text(json.dumps(checks,indent=2));print(checks,flush=True)
