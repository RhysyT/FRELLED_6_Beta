"""Real FITS/worker checks for Auto import and Quick preview."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import sys,json,time,copy,traceback
import numpy as np
from astropy.io import fits
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/loading-shortcuts');OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import jobs,modes,volumes,geometry,loading_shortcuts,ui,cache
viewer.register();check_setup_project();s=bpy.context.scene;s['frelled_viewer']=True;p=s.frelled;jobs.CACHE_ROOT=OUT/'cache'
s.frelled_encoding.encoding='LINEAR'
# Scientific/reset and component-bank checks use the native fallback.
s.frelled_encoding.renderer='EEVEE';p.blink_mode=False
def fixture(name,shape,constant=False):
    path=OUT/(name+'.fits');data=np.full(shape,3.,dtype='f4') if constant else np.arange(np.prod(shape),dtype='f4').reshape(shape)-20
    if not constant:data.flat[0]=np.nan;data.flat[-1]=np.inf
    if not path.exists():fits.writeto(path,data)
    return str(path),data
path,data=fixture('levels',(3,4,5));finite=data[np.isfinite(data)];expected=np.percentile(finite,[0,100,50,95])
constant,_=fixture('constant',(3,4,5),True)
def finish():
    limit=time.monotonic()+100
    while jobs.active or modes.active_build:
        assert time.monotonic()<limit,'timeout'
        jobs.poll_job();modes.poll();time.sleep(.002)
def appearance():return copy.deepcopy(modes.snapshot(s))
def counts():return {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','node_groups','images','collections')}
def assert_auto():
    assert len(volumes.entries(s))==1 and modes.current(s)=='2D' and not s.get('frelled_components'),p.status
    np.testing.assert_allclose([p.data_min,p.data_max,p['live_low'],p['live_high']],expected,rtol=1e-6)
    defaults=loading_shortcuts.settings(p,defaults=True)
    exempt={'filepath','data_min','data_max','spectral_stretch','show_fits'}
    for key,val in loading_shortcuts.settings(p).items():
        if key not in exempt:
            if isinstance(val,(int,float,list)):np.testing.assert_allclose(val,defaults[key],err_msg=key)
            else:assert val==defaults[key],(key,val,defaults[key])
    assert abs(p.spectral_stretch-5/3)<1e-6
    assert not p.show_fits, 'Automatic loading must preserve initially unchecked FITS visibility'
    assert set(modes.manifest(s)['projections'])=={'XY','XZ','ZY'}
    assert modes.manifest(s)['settings']==dict(low=expected[0],high=expected[1],log=False)
checks={}
try:
    for enabled,text in [(True,'Set the opacity with one FITS file and the colour using another (requires Eevee).'),(False,'Display multiple FITS files as fully independent volumes')]:
        assert ui.FRELLED_OT_components.description(None,type('P',(),{'enabled':enabled})())==text
    assert bpy.ops.frelled.components.get_rna_type().name==''
    checks['selector_tooltips']=True
    p.filepath=path;p.data_min=5;p.data_max=-5;p.log_scale=True;p.independent_colours=True;p.colour_log=True
    p.scheme='hot';p.brightness=.4;p.opacity=.7;p.velocity_enabled=True;p.sparse_factor=3;p.show_fits=False
    for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,False);setattr(p,'import_'+axis,False)
    s['frelled_components']=True;s['frelled_mode']='2D'
    jobs.start_job(s,'auto');assert jobs.active['phase']=='levels';finish();assert_auto()
    checks['auto_fresh_defaults_four_percentiles']=True
    # Separate banks and companions are discarded only at a successful auto commit.
    jobs.start_job(s,'export',volume_action='add',source=path);finish()
    modes.request_mode(s,'2D');finish();p.scheme='plasma';p.opacity=.6;p['live_low']=-10.;p['live_high']=10.
    p.lower_cut=12;p.upper_cut=88;p.additional_filepath='draft';s['frelled_components']=True
    old=s['frelled_dataset'];snap=appearance();settings=loading_shortcuts.settings(p);resources=counts()
    jobs.start_job(s,'auto');jobs.cancel_job()
    assert s['frelled_dataset']==old and appearance()==snap and loading_shortcuts.settings(p)==settings and counts()==resources
    checks['cancel_levels_keeps_view_and_settings']=True
    jobs.start_job(s,'auto')
    while jobs.active and jobs.active['builder'] is None:jobs.poll_job();time.sleep(.002)
    assert jobs.active and jobs.active['builder'];jobs.poll_job();jobs.cancel_job()
    assert s['frelled_dataset']==old and appearance()==snap and loading_shortcuts.settings(p)==settings and counts()==resources
    checks['cancel_construction_keeps_view_and_settings']=True
    original=volumes.activate
    def fail(scene):original(scene);raise RuntimeError('injected auto activation failure')
    volumes.activate=fail;jobs.start_job(s,'auto');finish();volumes.activate=original
    assert s['frelled_dataset']==old and appearance()==snap and loading_shortcuts.settings(p)==settings and counts()==resources
    assert modes.current(s)=='2D' and s.get('frelled_components')
    checks['auto_activation_rollback']=True
    jobs.start_job(s,'auto');finish();assert_auto()
    assert len(p.volume_items)==1
    checks['auto_replaces_multiple_resets_both_banks']=True
    old=s['frelled_dataset'];settings=loading_shortcuts.settings(p);snap=appearance()
    jobs.start_job(s,'auto',source=constant);finish()
    assert s['frelled_dataset']==old and appearance()==snap and loading_shortcuts.settings(p)==settings
    checks['constant_auto_fails_without_mutation']=True
    # Preview changes only coverage; preserve live ranges, log, tint, opacity, stretch and modes.
    modes.request_mode(s,'3D');finish()
    p.scheme='viridis';p.independent_colours=True;p.colour_log=True;p.log_scale=True;p.opacity=.23;p.clip_alpha=.01
    p.base_colour=(.7,.5,.8);p.brightness=.1;p.contrast=1.2;p.affect_transparency=False;p.spectral_stretch=2.7
    p['live_low']=-10.;p['live_high']=23.;p['colour_low']=30.;p['colour_high']=-3.
    geometry.set_appearance(s);snap=appearance();settings=loading_shortcuts.settings(p)
    jobs.start_job(s,'preview');finish()
    assert set(modes.manifest(s)['projections'])=={'XY'} and appearance()==snap,p.status
    for key,val in settings.items():
        if not key.startswith(('import_','export_')):assert loading_shortcuts.settings(p)[key]==val,key
    assert jobs.selected(p,'export')==jobs.selected(p,'import')==['XY']
    checks['preview_preserves_all_display_settings']=True
    # Exercise all shortest axes and an exact cube through real loads.
    for name,shape,axis in [('short_y',(5,2,4),'XZ'),('short_x',(5,4,2),'ZY'),('cube',(3,3,3),'XY')]:
        source,_=fixture(name,shape);p.filepath=source
        snap=appearance();jobs.start_job(s,'preview');finish()
        assert set(modes.manifest(s)['projections'])=={axis} and appearance()==snap,(axis,p.status)
        assert jobs.selected(p,'export')==jobs.selected(p,'import')==[axis]
    checks['shortest_XY_XZ_ZY_cube_tie']=True
    modes.request_mode(s,'2D');finish();p.scheme='cold';p.opacity=.42;geometry.set_appearance(s);snap=appearance()
    jobs.start_job(s,'preview');finish();assert modes.current(s)=='2D' and appearance()==snap
    checks['preview_2D_preserves_bank']=True
    # Ordinary levels still returns only the requested pair, without loading/resetting.
    p.lower_cut=10;p.upper_cut=90;old=s['frelled_dataset'];jobs.start_job(s,'levels');finish()
    assert s['frelled_dataset']==old
    source_data=fits.getdata(p.filepath);pair=np.percentile(source_data[np.isfinite(source_data)],[10,90])
    np.testing.assert_allclose([p.data_min,p.data_max],pair,rtol=1e-6)
    checks['ordinary_levels_unchanged']=True
    p.filepath=path;jobs.start_job(s,'auto');finish();assert_auto()
    check_save(filepath=str(OUT/'auto-review.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'auto-review.blend'),use_scripts=False)
    s=bpy.context.scene;p=s.frelled;modes.reopen(s);assert_auto()
    checks['auto_save_reopen']=True
    # A preview in component mode must retain selection and both appearance banks.
    modes.request_mode(s,'3D');finish()
    jobs.start_job(s,'export',volume_action='add',source=path);finish()
    volumes.structural(s,'component',component=True);finish()
    volumes.select(s,1);p.scheme='plasma';p.opacity=.4;p.spectral_stretch=2.2;geometry.set_appearance(s)
    selected_id=volumes.active(s)['id'];snap=appearance();settings=loading_shortcuts.settings(p)
    jobs.start_job(s,'preview');finish()
    assert s.get('frelled_components') and len(volumes.entries(s))==2 and volumes.active(s)['id']==selected_id
    assert appearance()==snap and jobs.selected(p,'import')==jobs.selected(p,'export')==['XY']
    for key,val in settings.items():
        if not key.startswith(('import_','export_')):assert loading_shortcuts.settings(p)[key]==val,key
    checks['component_preview_keeps_selection_and_settings']=True
    old=s['frelled_dataset'];snap=appearance();settings=loading_shortcuts.settings(p);resources=counts()
    volumes.activate=fail;jobs.start_job(s,'preview');finish();volumes.activate=original
    assert s['frelled_dataset']==old and appearance()==snap and loading_shortcuts.settings(p)==settings and counts()==resources
    checks['preview_activation_rollback']=True
    # An auto import may replace a differently sized existing multi-volume scene.
    different,_=fixture('different',(2,3,4));jobs.start_job(s,'auto',source=different);finish()
    assert len(volumes.entries(s))==1 and modes.manifest(s)['shape']==[2,3,4]
    checks['auto_replaces_different_grid']=True
    old=s['frelled_dataset'];snap=appearance();settings=loading_shortcuts.settings(p)
    jobs.start_job(s,'auto',source=path);identity=cache.identity
    def changed(source):
        value=identity(source);value['mtime_ns']+=1;return value
    cache.identity=changed;finish();cache.identity=identity
    assert s['frelled_dataset']==old and appearance()==snap and loading_shortcuts.settings(p)==settings
    checks['changed_source_between_phases_rejected']=True
    # Previously accepted scalar exports remain compatible after the levels-only extension.
    previous_root=check_work('projects/components/Assets/Cubes')
    previous=json.loads(next(previous_root.glob('A__export__*/bundle.json')).read_text())['request']
    assert previous['exporter']==cache.exporter_id()
    assert cache.resolve(previous_root,previous,['XY']) is not None
    checks['previous_scalar_cache_reused']=True
    checks['complete']=True
except Exception:
    checks['error']=traceback.format_exc();raise
finally:
    (OUT/'checks.json').write_text(json.dumps(checks,indent=2));print(checks,flush=True)
