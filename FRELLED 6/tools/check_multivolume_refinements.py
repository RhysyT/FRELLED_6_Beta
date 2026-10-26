"""Header preflight, explicit Add action, and automatic stretch checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
import json,sys,time,traceback
import numpy as np
from astropy.io import fits
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/multi-volume-refinements');OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import jobs,modes,volumes,cache,ui,spectral,fits_data,fits_metadata
viewer.register();check_setup_project();s=bpy.context.scene;s['frelled_viewer']=True;p=s.frelled
checks={}
def finish():
    end=time.monotonic()+60
    while jobs.active or modes.active_build:
        assert time.monotonic()<end
        jobs.poll_job();modes.poll();time.sleep(.002)
def counts():return tuple(len(getattr(bpy.data,k)) for k in ('objects','meshes','images','materials','node_groups'))
try:
    # Metadata selection agrees with actual reading, including singleton and extension cases.
    cube=np.arange(60,dtype=np.int16).reshape(3,4,5)
    fixtures={
      'primary.fits':fits.HDUList([fits.PrimaryHDU(cube)]),
      'single.fits':fits.HDUList([fits.PrimaryHDU(cube[:1])]),
      'four.fits':fits.HDUList([fits.PrimaryHDU(cube[None])]),
      'extension.fits':fits.HDUList([fits.PrimaryHDU(),fits.ImageHDU(cube)]),
      'compressed.fits':fits.HDUList([fits.PrimaryHDU(),fits.CompImageHDU(cube)]),
      'gzip.fits.gz':fits.HDUList([fits.PrimaryHDU(cube)]),
      'scaled.fits':fits.HDUList([fits.PrimaryHDU(cube)])}
    fixtures['scaled.fits'][0].header['BSCALE']=2.;fixtures['scaled.fits'][0].header['BZERO']=3.
    for name,hdus in fixtures.items():
        path=OUT/name;hdus.writeto(path,overwrite=True)
        metadata=fits_metadata.cube_metadata(path);data,actual=fits_data.select_cube(path)
        assert metadata==actual and list(data.shape)==metadata['shape']
        with fits.open(path,do_not_scale_image_data=True) as opened:
            fits_metadata._cube_metadata(opened)
            assert all('data' not in h.__dict__ for h in opened)
    ambiguous=OUT/'ambiguous.fits'
    fits.HDUList([fits.PrimaryHDU(),fits.ImageHDU(cube),fits.ImageHDU(cube)]).writeto(ambiguous,overwrite=True)
    try:fits_metadata.cube_metadata(ambiguous);raise AssertionError('ambiguous image accepted')
    except ValueError:pass
    checks['header_only_selection_parity']=True
    assert spectral.cube_factor((80,270,300))==3.75
    assert spectral.cube_factor((221,1102,816))==816/221
    jobs.CACHE_ROOT=check_work('viewer-checks/multi-volume-implementation/cache')
    p.filepath=str(check_work('viewer-checks/multi-volume-implementation/A.fits'))
    p.data_min=0;p.data_max=1;p.log_scale=False;p.sparse_factor=2
    for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,False);setattr(p,'import_'+axis,True)
    original_launch=jobs.launch
    def forbidden(*a,**k):raise AssertionError('Unexpected exporter/cache resolution')
    jobs.launch=forbidden
    jobs.start_job(s,'export');finish();assert len(volumes.entries(s))==1
    assert abs(p.spectral_stretch-9/5)<1e-6
    checks['first_import_stretch_to_cube']=True
    p.spectral_stretch=4.5;old=s['frelled_dataset'];resources=counts()
    pending=str(check_input('NGC2903_CO_21_p2_SN.fits'))
    assert bpy.ops.frelled.add_volume(filepath=pending)=={'FINISHED'}
    assert not jobs.active and p.additional_filepath==pending and counts()==resources and s['frelled_dataset']==old
    resolver=cache.resolve;cache.resolve=forbidden
    try:
        for exports in (True,False):
            for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,exports)
            try:jobs.start_job(s,'export',volume_action='add',source=pending);raise AssertionError('mismatch accepted')
            except ValueError as exc:assert 'do not match' in str(exc)
            assert not jobs.active and s['frelled_dataset']==old and counts()==resources and p.spectral_stretch==4.5
    finally:cache.resolve=resolver
    checks['mismatch_before_cache_or_worker_and_selection_inert']=True
    bpy.ops.frelled.add_volume(filepath=p.filepath)
    assert bpy.ops.frelled.load_volume()=={'FINISHED'};finish()
    assert len(volumes.entries(s))==2 and not p.additional_filepath and p.spectral_stretch==4.5
    modes.request_mode(s,'2D');finish()
    assert modes.ready(s,'2D') and p.spectral_stretch==4.5 and not s.get('frelled_slice_error')
    checks['explicit_load_and_shared_stretch_both_modes']=True
    volumes.structural(s,'remove');finish()
    jobs.start_job(s,'export');finish();assert abs(p.spectral_stretch-9/5)<1e-6
    p.spectral_stretch=4.5
    for axis in ('xy','xz','zy'):setattr(p,'import_'+axis,False);setattr(p,'export_'+axis,True)
    jobs.start_job(s,'export');finish();assert p.spectral_stretch==4.5
    for axis in ('xy','xz','zy'):setattr(p,'import_'+axis,True);setattr(p,'export_'+axis,False)
    jobs.start_job(s,'export');jobs.poll_job();jobs.cancel_job();assert p.spectral_stretch==4.5
    checks['replacement_default_export_only_cancel_preserved']=True
    assert 'DEFAULT_CLOSED' not in ui.FRELLED_PT_loading.bl_options
    assert all('DEFAULT_CLOSED' in cls.bl_options for cls in (ui.FRELLED_PT_volumes,ui.FRELLED_PT_advanced,ui.FRELLED_PT_display_advanced,ui.FRELLED_PT_velocity))
    assert ui.FRELLED_PT_volumes.bl_label=='Multi-volume display'
    checks['panel_defaults']=True
    checks['complete']=True
except Exception:
    checks['error']=traceback.format_exc();raise
finally:
    (OUT/'checks.json').write_text(json.dumps(checks,indent=2));print(checks,flush=True)
