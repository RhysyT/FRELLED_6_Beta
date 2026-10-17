"""Disposable real M33 viewport/panel inspection; launch with isolated preferences."""
from pathlib import Path
import sys,json,time,traceback
import bpy
from mathutils import Vector
bpy.context.preferences.use_preferences_save=False
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/analysis-axes/gui';OUT.mkdir(parents=True,exist_ok=True)
expected_config=OUT/'isolated-user/config'
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==expected_config.resolve(), 'GUI test config must be isolated'
import viewer
from viewer import analysis,axes,runtime,modes
viewer.register()
phase=0;start=time.monotonic();report={}

def run():
    global phase
    try:
        assert time.monotonic()-start<120
        s=bpy.context.scene;p=s.frelled;a=s.frelled_analysis
        area=max((ar for ar in bpy.context.screen.areas if ar.type=='VIEW_3D'),key=lambda ar:ar.width*ar.height)
        region=area.spaces.active.region_3d
        if phase==0:
            runtime.setup();analysis.ensure(s)
            a.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
            p.spectral_stretch=3.75
            assert analysis.redraw(s),a.status
            area.spaces.active.shading.type='MATERIAL'
            region.view_perspective='ORTHO'
            region.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
            region.view_location=(65,150,135);region.view_distance=550
            ui_region=next(r for r in area.regions if r.type=='UI')
            ui_region.active_panel_category='FITS Analysis'
            phase=1;return 6
        if phase==1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-analysis-front.png'))
            report['analysis_tab']=next(r for r in area.regions if r.type=='UI').active_panel_category
            report['isolated_config']=str(Path(bpy.utils.user_resource('CONFIG')).resolve())
            report['preferences_autosave_disabled']=not bpy.context.preferences.use_preferences_save
            assert report['analysis_tab']=='FITS Analysis'
            before=s['frelled_axes_model'];p.spectral_stretch=1.5
            region.view_rotation=Vector((.4,-1,.55)).to_track_quat('Z','Y')
            report['stretch_keeps_science']=before==s['frelled_axes_model']
            phase=2;return 3
        if phase==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-analysis-oblique.png'))
            a.sky='GALACTIC'
            assert bpy.ops.frelled.redraw_axes()=={'FINISHED'}
            a.label_size=.8
            phase=3;return 3
        if phase==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-analysis-galactic.png'))
            a.hide=True
            assert all(ob.hide_get() for ob in axes.collection(s).objects)
            a.hide=False
            report['actual_operator_hide_label_size']=True
            a.sky='NATIVE';a.label_size=1;p.spectral_stretch=3.75;analysis.redraw(s)
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-analysis-viewer.blend'))
            (OUT/'checks.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender()
            return None
    except Exception:
        report['failure']=traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report,indent=2))
        print(report['failure']);bpy.ops.wm.quit_blender()
        return None
    return 1

bpy.app.timers.register(run,first_interval=2)
