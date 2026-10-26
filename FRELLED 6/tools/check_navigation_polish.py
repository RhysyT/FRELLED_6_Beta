"""M33-only load/cursor follow-up; GUI option captures the compact panel."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
import json,sys,time,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/navigation-polish');OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import navigation as nav,analysis,jobs,runtime
GUI='--gui' in sys.argv
if GUI:
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
    bpy.context.preferences.use_preferences_save=False
    analysis.FRELLED_PT_analysis_files.bl_options={'DEFAULT_CLOSED'}
    analysis.FRELLED_PT_analysis_coordinates.bl_options={'DEFAULT_CLOSED'}
viewer.register();check_setup_project();s=bpy.context.scene;s['frelled_viewer']=True
p=s.frelled;a=s.frelled_analysis;n=s.frelled_navigation
p.filepath=str(check_input('M33.fits'))
p.spectral_stretch=3.75
s.view_settings.view_transform='Standard';s.view_settings.look='None'
area=next(ar for ar in bpy.context.screen.areas if ar.type=='VIEW_3D')
region=next(r for r in area.regions if r.type=='WINDOW')
for kind in ('export','import'):
    for proj in ('xy','xz','zy'):setattr(p,kind+'_'+proj,False)
def centred():return all(abs(x-y)<1e-5 for x,y in zip(s.cursor.location,(150,40*p.spectral_stretch,135)))
if GUI:
    phase=0
    def run():
        global phase
        try:
            if phase==0:
                for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
                runtime.setup()
                with bpy.context.temp_override(area=area,region=region):bpy.ops.frelled.navigate(action='XY')
                area.spaces.active.shading.type='SOLID';s.cursor.location=(0,0,0)
                assert bpy.ops.frelled.job(operation='export')=={'FINISHED'}
                assert centred() and area.spaces.active.shading.type=='MATERIAL'
                # Fresh panel status must not duplicate the top instruction.
                n.status='';n.source_name=nav.PLACEHOLDER
                phase=1;return 2
            if phase==1:
                next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
                phase=2;return 4
            if phase==2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'compact-equatorial.png'))
                n.sky='GALACTIC';phase=3;return 2
            bpy.ops.screen.screenshot(filepath=str(OUT/'compact-galactic.png'))
            (OUT/'gui.json').write_text(json.dumps(dict(axes_only_material=True,cursor_centred=centred(),
                isolated_config=bpy.utils.user_resource('CONFIG'),preferences_autosave_disabled=not bpy.context.preferences.use_preferences_save),indent=2))
            bpy.ops.wm.quit_blender();return None
        except Exception:
            (OUT/'gui-error.txt').write_text(traceback.format_exc());bpy.ops.wm.quit_blender();return None
    bpy.app.timers.register(run,first_interval=2)
else:
    report={}
    area.spaces.active.shading.type='SOLID';s.cursor.location=(1,2,3)
    assert bpy.ops.frelled.job(operation='export')=={'FINISHED'}
    assert centred() and area.spaces.active.shading.type=='MATERIAL' and jobs.active is None
    report['axes_only_centres_and_enables_material']=True
    jobs.CACHE_ROOT=OUT/'cache'
    p.export_xy=p.import_xy=True;p.sparse_factor=40
    p.data_min=0;p.data_max=100;p.log_scale=False
    def finish():
        deadline=time.monotonic()+90
        while jobs.active:
            assert time.monotonic()<deadline
            jobs.poll_job();time.sleep(.01)
        assert not p.status.startswith('Failed'),p.status
    s.cursor.location=(1,2,3);jobs.start_job(s,'export');finish()
    assert s.get('frelled_dataset') and centred(),p.status
    report['real_two_slice_M33_load_centres']=True
    s.cursor.location=(4,5,6);p.export_xy=False;jobs.start_job(s,'export');finish()
    assert centred();report['cached_import_reload_centres']=True
    s.cursor.location=(7,8,9);p.import_xy=False;p.export_xy=True;jobs.start_job(s,'export');finish()
    assert centred();report['export_only_centres']=True
    a.filepath=str(OUT/'missing.fits');s.cursor.location=(10,11,12)
    p.export_xy=False;p.import_xy=True;jobs.start_job(s,'export');finish()
    assert centred();report['display_load_centres_despite_missing_analysis']=True
    s.cursor.location=(13,14,15);p.data_min=p.data_max
    try:jobs.start_job(s,'export')
    except ValueError:pass
    else:raise AssertionError('Invalid import unexpectedly accepted')
    assert tuple(s.cursor.location)==(13,14,15)
    report['failed_load_preserves_cursor']=True
    (OUT/'checks.json').write_text(json.dumps(report,indent=2));print(report)
