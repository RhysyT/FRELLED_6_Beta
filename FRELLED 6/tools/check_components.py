"""Tiny real exports: component roles, lifecycle and transaction checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import sys,json,time,copy,traceback
import numpy as np
from astropy.io import fits
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/components');OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import jobs,modes,geometry,volumes,components,ui
viewer.register();check_setup_project();scene=bpy.context.scene;scene['frelled_viewer']=True;p=scene.frelled
jobs.CACHE_ROOT=OUT/'cache'
scene.frelled_encoding.renderer='EEVEE';p.blink_mode=False
for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,True);setattr(p,'import_'+axis,True)
p.sparse_factor=0;p.data_min=0;p.data_max=1
z,y,x=np.mgrid[:3,:4,:5]
for name,data in [('A',(.1+x*.13+y*.04+z*.06)),('B',(x*.04+y*.15+z*.1)),('bad',np.zeros((2,4,5)))]:
    path=OUT/(name+'.fits')
    if not path.exists():fits.writeto(path,data.astype('f4'))
def finish():
    limit=time.monotonic()+120
    while jobs.active or modes.active_build:
        assert time.monotonic()<limit,'timeout'
        jobs.poll_job();modes.poll();time.sleep(.002)
def owned():return [c for c in scene.collection.children if c.get('frelled_owner')==scene.get('frelled_dataset')]
def counts():return {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','node_groups','images','collections')}
checks={}
try:
    assert ui.FRELLED_OT_add_volume.description(None,type('P',(),{'add_button':True})())=='Add an additional FITS file.'
    assert ui.FRELLED_OT_add_volume.description(None,type('P',(),{'add_button':False})())=='Select a FITS file to load.'
    for action in ('remove','up','down'):
        assert ui.FRELLED_OT_volume_list.description(None,type('P',(),{'action':action})())==('Remove the selected FITS file.' if action=='remove' else 'Change the volume order.')
    assert p.bl_rna.properties['additional_filepath'].description=='Full path to the additional FITS file to load.'
    checks['exact_tooltips']=True
    volumes.structural(scene,'component',component=True);assert components.enabled(scene)
    p.filepath=str(OUT/'A.fits');jobs.start_job(scene,'export');finish()
    primary=volumes.entries(scene)[0]['id'];p.opacity=.35;geometry.set_appearance(scene)
    p.spectral_stretch=2.5
    p.data_min=-.2;p.data_max=1.3;p.log_scale=True
    jobs.start_job(scene,'export',volume_action='add',source=str(OUT/'B.fits'));finish()
    assert len(volumes.entries(scene))==2,p.status
    secondary=volumes.active(scene)['id'];assert primary!=secondary
    assert p.filepath.endswith('A.fits')
    p.scheme='viridis';geometry.set_appearance(scene);volumes.stash(scene)
    assert all(len(c.objects[0].data.polygons)==len(modes.manifest(scene)['indices'][c['projection']]) for c in owned())
    assert all(len([n for n in m.node_tree.nodes if n.type=='TEX_IMAGE'])==2 for c in owned() for m in c.objects[0].data.materials)
    checks['two_inputs_one_stack_main_path']=True
    try:jobs.start_job(scene,'export',volume_action='add',source=str(OUT/'B.fits'));raise AssertionError('third file accepted')
    except ValueError:pass
    assert jobs.active is None
    checks['third_file_rejected_before_worker']=True
    old=scene['frelled_dataset'];resources=counts();snapshot=modes.snapshot(scene)
    volumes.structural(scene,'component',component=False);jobs.poll_job();jobs.cancel_job()
    assert components.enabled(scene) and scene['frelled_dataset']==old and counts()==resources and modes.snapshot(scene)==snapshot
    checks['cancel_toggle_preserves']=True
    original=volumes.activate
    def fail(s):original(s);raise RuntimeError('injected activation failure')
    volumes.activate=fail;volumes.structural(scene,'component',component=False);finish();volumes.activate=original
    assert components.enabled(scene) and scene['frelled_dataset']==old and counts()==resources
    checks['toggle_failure_rollback']=True
    volumes.structural(scene,'up');finish()
    assert components.main(scene,volumes.entries(scene))['id']==primary
    assert all(m['frelled_volume_id']==primary for c in owned() for m in c.objects[0].data.materials)
    checks['reorder_keeps_roles']=True
    modes.request_mode(scene,'2D');finish();assert modes.current(scene)=='2D' and not components.enabled(scene)
    for axis in modes.manifest(scene)['projections']:
        modes.project(scene,axis)
        for frame in (1,len(modes.manifest(scene)['indices'][axis])):
            scene.frame_set(frame);assert not scene.get('frelled_slice_error')
    assert all(len(c.objects[0].data.polygons)==2 for c in owned() if c.get('frelled_mode')=='2D')
    modes.request_mode(scene,'3D');finish();assert components.enabled(scene)
    checks['2D_overlay_and_3D_return']=True
    volumes.structural(scene,'component',component=False);finish();assert not components.enabled(scene)
    assert all(len(c.objects[0].data.polygons)==2*len(modes.manifest(scene)['indices'][c['projection']]) for c in owned())
    volumes.structural(scene,'component',component=True);finish();assert components.enabled(scene)
    checks['toggle_geometry']=True
    assert p.spectral_stretch==2.5
    # Reload through the main controls while the colour entry is selected.
    volumes.select(scene,next(i for i,v in enumerate(volumes.entries(scene)) if v['id']==secondary))
    jobs.start_job(scene,'export');finish()
    assert components.main(scene,volumes.entries(scene))['manifest']['source'].endswith('A.fits')
    assert next(v for v in volumes.entries(scene) if v['id']==secondary)['manifest']['source'].endswith('B.fits')
    p.data_min=-.2;p.data_max=1.3;p.log_scale=True
    jobs.start_job(scene,'export',volume_action='component_reload',source=str(OUT/'B.fits'));finish()
    assert len(volumes.entries(scene))==2 and components.main(scene,volumes.entries(scene))['id']==primary
    checks['reload_fixed_roles']=True
    volumes.select(scene,next(i for i,v in enumerate(volumes.entries(scene)) if v['id']==secondary))
    p.scheme='viridis';p.independent_colours=True;p['colour_low']=.1;p['colour_high']=.8;geometry.set_appearance(scene)
    volumes.visibility(scene,secondary,False)
    group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'] and g.get('frelled_colour_component'))
    assert group.nodes['Display parameters 0'].image.pixels[15]==0
    volumes.visibility(scene,secondary,True);assert group.nodes['Display parameters 0'].image.pixels[15]==1
    checks['live_companion_enable']=True
    check_save(filepath=str(OUT/'components.blend'))
    saved=copy.deepcopy(volumes.entries(scene))
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'components.blend'),use_scripts=False)
    scene=bpy.context.scene;p=scene.frelled;modes.reopen(scene)
    assert volumes.entries(scene)==saved and components.enabled(scene)
    assert components.main(scene,volumes.entries(scene))['id']==primary
    checks['save_reopen']=True
    volumes.structural(scene,'remove');finish();assert len(volumes.entries(scene))==1 and components.enabled(scene)
    assert components.main(scene,volumes.entries(scene))['id']==primary
    checks['remove_companion']=True
    volumes.structural(scene,'component',component=False);finish()
    for _ in range(2):
        jobs.start_job(scene,'export',volume_action='add',source=str(OUT/'B.fits'));finish()
    assert len(volumes.entries(scene))==3
    try:volumes.structural(scene,'component',component=True);raise AssertionError('three-entry component accepted')
    except ValueError:pass
    assert not components.enabled(scene) and len(volumes.entries(scene))==3 and jobs.active is None
    checks['oversized_list_toggle_rejected']=True
    checks['complete']=True
except Exception:
    checks['error']=traceback.format_exc();raise
finally:
    (OUT/'lifecycle.json').write_text(json.dumps(checks,indent=2));print(checks,flush=True)
