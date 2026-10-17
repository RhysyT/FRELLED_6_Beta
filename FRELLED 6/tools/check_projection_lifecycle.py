"""Visibility, sampled cache operations, console diagnostics and persistence."""
from pathlib import Path
import contextlib,io,json,sys,time,uuid
import bpy
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/projection-switch'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry,modes,jobs,cache,runtime,display_parameters
viewer.register(); scene=bpy.context.scene; scene['frelled_viewer']=True; scene['frelled_code_root']=str(ROOT)
p=scene.frelled; p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
p.data_min=.001; p.data_max=1.; p.log_scale=True; p.sparse_factor=2
jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/blender.json').read_text())['cache_root'])
report={}; log=io.StringIO()

def choices(exports,imports):
    for kind,axes in (('export',exports),('import',imports)):
        for axis in ('XY','XZ','ZY'): setattr(p,kind+'_'+axis.lower(),axis in axes)
def finish():
    deadline=time.monotonic()+90
    while jobs.active or modes.active_build:
        assert time.monotonic()<deadline
        jobs.poll_job(); modes.poll(); time.sleep(.003)
    assert not p.status.endswith('failed'),p.status

def collections():
    return [c for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset']]
def shown(): return [c for c in collections() if any(not ob.hide_get() for ob in c.objects)]

with contextlib.redirect_stdout(log):
    choices([],['XY','XZ']); jobs.start_job(scene,'export'); assert jobs.active['process'] is None; finish()
    assert p.status=='Loaded XY, XZ' and p.show_fits
    unrelated=bpy.data.objects.new('Unrelated object',None); scene.collection.objects.link(unrelated)
    p.show_fits=False
    assert all(c.hide_render and all(ob.hide_get() for ob in c.objects) for c in collections())
    assert not unrelated.hide_viewport and not unrelated.hide_render
    modes.request_mode(scene,'2D'); finish()
    modes.project(scene,'XZ'); scene.frame_set(5)
    assert not p.show_fits and not shown()
    p.show_fits=True; assert len(shown())==1 and shown()[0]['projection']=='XZ'
    p.independent_colours=True; p.colour_log=False
    p['live_low']=.8; p['live_high']=.01; p['colour_low']=.6; p['colour_high']=.04
    geometry.set_appearance(scene); two=modes.snapshot(scene)
    group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'] and g.get('frelled_mode')=='2D')
    params=tuple(group.nodes['Display parameters 0'].image.pixels[:])
    assert params[0]>params[1] and params[2]>params[3]
    resources={k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','images','node_groups')}
    for i in range(12):
        p['colour_low']=.5+.02*i; geometry.set_appearance(scene)
    assert resources=={k:len(getattr(bpy.data,k)) for k in resources}
    p['colour_low']=.6; geometry.set_appearance(scene)
    modes.request_mode(scene,'3D'); finish()
    p['live_low']=.05; p['live_high']=.7; p.brightness=.15; geometry.set_appearance(scene)
    modes.request_mode(scene,'2D'); finish(); assert modes.snapshot(scene)==two
    p.show_fits=False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-refined.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-refined.blend'),use_scripts=False)
    scene=bpy.context.scene; p=scene.frelled
    assert not p.show_fits and not shown() and modes.snapshot(scene)==two
    for g in bpy.data.node_groups:
        if g.get('frelled_owner')==scene['frelled_dataset']:
            assert g.nodes['Display parameters 0'].image.packed_file is not None
    p.show_fits=True; assert len(shown())==1
    # No pending mutation when values are unchanged, including float32 constants.
    writes=[]; original=geometry.display_parameters.update
    def observe(group,values):
        changed=original(group,values); writes.append(changed); return changed
    geometry.display_parameters.update=observe
    geometry.set_appearance(scene); geometry.set_appearance(scene)
    geometry.display_parameters.update=original
    assert not any(writes)
    # Preserve stationary 2D recovery despite skipping unchanged orbit work.
    runtime.tick()
    original_image=geometry.dataset_image
    def unavailable(*args,**kwargs): raise FileNotFoundError('restorable slice')
    geometry.dataset_image=unavailable
    scene['frelled_slice_error']=True
    runtime.tick(); assert scene.get('frelled_slice_error')
    geometry.dataset_image=original_image
    runtime.tick(); assert not scene.get('frelled_slice_error')
    # Cancel after construction creates its parameter image; retain all old resources.
    resources={k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','images','node_groups')}
    choices([],['XY']); token=scene['frelled_dataset']
    jobs.start_job(scene,'export'); jobs.poll_job(); assert jobs.active
    jobs.cancel_job()
    assert token==scene['frelled_dataset']
    assert resources=={k:len(getattr(bpy.data,k)) for k in resources}
    report.update(stationary_missing_image_recovery=True,staged_parameter_cleanup=True)
    # Request a nonexistent cached range: brief UI status, console gives skipped axes.
    p.data_max=2.; choices([],['ZY']); token=scene['frelled_dataset']; jobs.start_job(scene,'export'); finish()
    assert p.status=='No requested images available' and scene['frelled_dataset']==token
    assert 'Skipped unavailable projections: ZY' in log.getvalue()
    # Missing-image diagnostics are sent to the console.
    p.data_max=1.; request=dict(source=str(Path(p.filepath).resolve()),source_identity=cache.identity(p.filepath),
        exporter=cache.exporter_id(),settings=dict(low=p.data_min,high=p.data_max,log=True),sparse_factor=2)
    original_validate=cache.validate_projection
    def missing(*args): raise FileNotFoundError('injected missing XY_00000.png')
    cache.validate_projection=missing
    assert cache.resolve(jobs.CACHE_ROOT,request,['XY']) is None
    cache.validate_projection=original_validate
    assert 'injected missing XY_00000.png' in log.getvalue()
    # Actual export-only on a tiny fixture, with the retired property still saved as True.
    p.filepath=str(ROOT/'work/viewer-checks/advanced/tiny.fits'); p.data_min=-.1; p.data_max=1.; p.sparse_factor=1
    p['export_colours']=True
    jobs.CACHE_ROOT=OUT/('export-cache-'+uuid.uuid4().hex[:8])
    choices(['XY'],[]); before=(scene['frelled_dataset'],modes.snapshot(scene))
    jobs.start_job(scene,'export'); finish()
    assert before==(scene['frelled_dataset'],modes.snapshot(scene)) and p.status=='Export complete'
    assert not list(jobs.CACHE_ROOT.glob('*__colour__*'))
    text=log.getvalue(); assert 'Exporting slices:' in text and 'Images:' in text
    assert 'Image folders listed' not in text
report.update(show_fits_modes_and_save=True,unrelated_object_preserved=True,reversed_ranges_persist=True,
    no_scalar_or_mesh_rebuild=True,unchanged_update_is_noop=True,console_diagnostics=True,scalar_export_only=True,
    packed_control_images=True)
(OUT/'console-check.log').write_text(log.getvalue(),encoding='utf-8')
(OUT/'lifecycle.json').write_text(json.dumps(report,indent=2))
viewer.unregister(); print('PROJECTION_LIFECYCLE_PASSED',flush=True)
