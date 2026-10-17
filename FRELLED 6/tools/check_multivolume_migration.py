"""Saved single-viewer adoption, worker cancellation and source-change rollback."""
from pathlib import Path
import sys,json,time,os,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=ROOT/'work/viewer-checks/multi-volume-implementation'
import viewer
from viewer import volumes,modes,jobs,geometry,runtime
viewer.register();checks={}
try:
    bpy.app.handlers.load_post.remove(runtime.after_load)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/viewer-checks/voxel-coordinates/M33-voxel.blend'),use_scripts=False)
    s=bpy.context.scene;p=s.frelled
    meshes={o.name:(o.data.as_pointer(),[tuple(v.co) for v in o.data.vertices]) for o in s.objects if o.type=='MESH'}
    groups={g.name:list(g.nodes['Display parameters 0'].image.pixels[:]) for g in bpy.data.node_groups if g.get('frelled_owner')==s.get('frelled_dataset')}
    before=modes.snapshot(s);count=len(bpy.data.images);stretch=p.spectral_stretch
    assert not volumes.entries(s)
    modes.reopen(s)
    assert len(volumes.entries(s))==1 and p.spectral_stretch==stretch and modes.snapshot(s)==before
    assert meshes=={o.name:(o.data.as_pointer(),[tuple(v.co) for v in o.data.vertices]) for o in s.objects if o.type=='MESH'}
    assert groups=={g.name:list(g.nodes['Display parameters 0'].image.pixels[:]) for g in bpy.data.node_groups if g.get('frelled_owner')==s.get('frelled_dataset')}
    assert len(bpy.data.images)==count
    source_token=volumes.active(s)['source_token'];assert source_token!=s['frelled_dataset']
    modes.reopen(s);assert volumes.active(s)['source_token']==source_token
    checks['old_viewer_adoption_pixel_parameters_geometry_unchanged']=True
    # Simulate a still older inactive snapshot without newer controls.
    del s['frelled_volumes'];volumes._cached.clear()
    banks=json.loads(s['frelled_display_banks'])
    for bank in banks.values():
        for key in ('live_low','live_high','colour_low','colour_high','velocity_enabled','velocity_scheme'):bank.pop(key,None)
    s['frelled_display_banks']=json.dumps(banks);volumes.ensure(s);volumes.update_all(s)
    checks['partial_old_snapshot_defaults']=True
    bpy.app.handlers.load_post.append(runtime.after_load)
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'multiple.blend'),use_scripts=False)
    s=bpy.context.scene;p=s.frelled;modes.reopen(s);jobs.CACHE_ROOT=OUT/'cache'
    def counts():return {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','node_groups','images')}
    def finish():
        limit=time.monotonic()+90
        while jobs.active or modes.active_build:
            assert time.monotonic()<limit
            jobs.poll_job();modes.poll();time.sleep(.001)
    ai=next(i for i,v in enumerate(volumes.entries(s)) if v['name']=='A.fits');volumes.select(s,ai)
    old=s['frelled_dataset'];before=counts();appearance=modes.snapshot(s)
    jobs.start_job(s,'levels');assert jobs.active['process'] is not None;jobs.cancel_job()
    assert s['frelled_dataset']==old and counts()==before and modes.snapshot(s)==appearance
    checks['external_worker_cancel_retains_view']=True
    for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,False)
    jobs.start_job(s,'export',volume_action='add',source=p.filepath);jobs.poll_job()
    source=Path(p.filepath);stat=source.stat();os.utime(source,ns=(stat.st_atime_ns,stat.st_mtime_ns+1000000))
    try:finish()
    finally:os.utime(source,ns=(stat.st_atime_ns,stat.st_mtime_ns))
    assert s['frelled_dataset']==old and counts()==before and modes.snapshot(s)==appearance
    checks['source_changed_during_construction_rollback']=True
    # Reload must not reapply the first-overlay default or discard an edited name.
    p.opacity=.37;p.volume_items[p.volume_index].name='Edited source name'
    volumes.stash(s);active_id=volumes.active(s)['id']
    saved_banks=json.loads(json.dumps(volumes.active(s)['banks']))
    jobs.start_job(s,'export');finish()
    assert volumes.active(s)['id']==active_id and volumes.active(s)['name']=='Edited source name'
    assert all(volumes.active(s)['banks'][mode]['opacity']==bank['opacity'] for mode,bank in saved_banks.items())
    checks['selected_reload_preserves_overlay_opacity_and_name']=True
    # Ordinary replacement of a sole volume resets stretch and keeps settings.
    volumes.structural(s,'remove');finish();assert len(volumes.entries(s))==1
    p.spectral_stretch=4;before=modes.snapshot(s);jobs.start_job(s,'export');finish()
    shape=modes.manifest(s)['shape']
    assert abs(p.spectral_stretch-shape[2]/shape[0])<1e-6 and p.scheme==before['scheme']
    checks['single_reload_reset']=True
    sources={v['source_token'] for v in volumes.entries(s)};token=s['frelled_dataset'];filepath=p.filepath
    volumes.structural(s,'remove')
    assert not s.get('frelled_dataset') and not volumes.entries(s) and not p.volume_items
    assert Path(filepath).is_file()
    assert not any(im.get('frelled_owner') in sources|{token} for im in bpy.data.images)
    checks['remove_last_releases_only_viewer_resources']=True
    jobs.start_job(s,'export');finish()
    assert len(volumes.entries(s))==1 and s.get('frelled_dataset') and len(p.volume_items)==1
    assert not s.get('frelled_slice_error')
    checks['reload_after_empty_viewer']=True
    checks['complete']=True
except Exception:
    checks['error']=traceback.format_exc();raise
finally:
    (OUT/'migration.json').write_text(json.dumps(checks,indent=2));print(checks,flush=True)
