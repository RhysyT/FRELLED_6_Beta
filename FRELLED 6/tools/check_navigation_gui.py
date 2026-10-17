"""Disposable M33 panel/lookup check. Requires an isolated Blender config."""
from pathlib import Path
import sys, json, time, traceback
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/navigation/gui';OUT.mkdir(parents=True,exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import navigation as nav, analysis, runtime
analysis.FRELLED_PT_analysis_files.bl_options={'DEFAULT_CLOSED'}
analysis.FRELLED_PT_analysis_coordinates.bl_options={'DEFAULT_CLOSED'}
viewer.register()
phase=0;started=time.monotonic();report={}
def run():
    global phase
    try:
        assert time.monotonic()-started<100
        s=bpy.context.scene
        area=max((ar for ar in bpy.context.screen.areas if ar.type=='VIEW_3D'),key=lambda a:a.width*a.height)
        region=next(r for r in area.regions if r.type=='WINDOW')
        if phase==0:
            s['frelled_viewer']=True
            for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
            runtime.setup()
            s.frelled.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
            s.frelled.spectral_stretch=3.75
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.frelled.navigate(action='XY')
                bpy.ops.frelled.navigate(action='CENTRE')
            assert analysis.redraw(s)
            runtime.frame_cube(s,(80,270,300))
            area.spaces.active.shading.type='MATERIAL'
            phase=4;return 1
        if phase==4:
            next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
            s.frelled_navigation.source_name='M33'
            assert bpy.ops.frelled.navigate(action='LOOKUP')=={'FINISHED'}
            phase=1;return .5
        if phase==1:
            if nav._lookup:return .2
            p=s.frelled_navigation
            assert 'Sky coordinates found' in p.status,p.status
            assert 'Spectral coordinate found' in p.status,p.status
            report['live_lookup_status']=p.status
            report['resolved']=[p.longitude,p.latitude,p.spectral]
            phase=2;return 4
        if phase==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'navigation-equatorial.png'))
            with bpy.context.temp_override(area=area,region=region):
                assert bpy.ops.frelled.navigate(action='TAKE')=={'FINISHED'}
                assert bpy.ops.frelled.navigate(action='WHERE')=={'FINISHED'}
            s.frelled_navigation.sky='GALACTIC'
            phase=3;return 3
        if phase==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'navigation-galactic.png'))
            report['isolated_config']=bpy.utils.user_resource('CONFIG')
            report['preferences_autosave_disabled']=not bpy.context.preferences.use_preferences_save
            report['cursor_visible']=area.spaces.active.overlay.show_cursor
            (OUT/'checks.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender();return None
    except Exception:
        report['failure']=traceback.format_exc();print(report['failure'])
        (OUT/'checks.json').write_text(json.dumps(report,indent=2))
        bpy.ops.wm.quit_blender();return None
    return .5
bpy.app.timers.register(run,first_interval=2)
