"""Isolated actual survey panels, live imagery and undo/redo inspection."""
from pathlib import Path
import sys,json,time,traceback
import bpy
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/surveys/gui';OUT.mkdir(parents=True,exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False;bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref();raise SystemExit
import viewer
from viewer import surveys as v,regions,analysis,navigation,runtime
for cls in (analysis.FRELLED_PT_analysis_files,analysis.FRELLED_PT_analysis_coordinates,navigation.FRELLED_PT_navigation,regions.FRELLED_PT_regions):
    cls.bl_options={'DEFAULT_CLOSED'}
viewer.register()
results=json.loads((OUT.parent/'live-results.json').read_text(encoding='utf-8'))
phase=0;started=time.monotonic();report={}
def run():
    global phase
    try:
        assert time.monotonic()-started<90
        s=bpy.context.scene;area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        ui=next(r for r in area.regions if r.type=='UI')
        window=next(r for r in area.regions if r.type=='WINDOW')
        if phase==0:
            s['frelled_viewer']=True
            for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
            runtime.setup();s.frelled.spectral_stretch=2;s.frelled_analysis.filepath=str(OUT.parent/'source.fits')
            p=s.frelled_mapping.survey;s.frelled_mapping.product='SURVEY';p.survey='SDSS';p.survey_format='RGB'
            owner=regions.create(bpy.context,'Survey_001','CUBOID',(20,3,16),np.diag((40,6,32)))
            result=next(r for r in results if r['product']['hips']=='CDS/P/SDSS9/color')
            v.build(s,owner,result,v.settings(p));v.update(s)
            area.spaces.active.shading.type='MATERIAL';r=area.spaces.active.region_3d
            r.view_perspective='ORTHO';r.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y');r.view_location=(20,0,16);r.view_distance=70
            phase=1;return 3
        if phase==1:
            ui.active_panel_category='FITS Analysis';phase=2;return 3
        if phase==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'rgb.png'))
            p=s.frelled_mapping.survey;p.survey='DSS2';p.survey_format='BAND';p.survey_band='blue'
            for ob in v.objects(s):ob['frelled_mapping_hidden']=True
            owner=regions.regions(s)[0]
            result=next(r for r in results if r['product']['hips']=='CDS/P/DSS2/blue')
            v.build(s,owner,result,v.settings(p));v.update(s)
            phase=3;return 3
        if phase==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'band.png'))
            report['isolated_config']=bpy.utils.user_resource('CONFIG');report['preferences_autosave_disabled']=not bpy.context.preferences.use_preferences_save
            # Explicit checkpoints exercise Blender's memory undo for owned
            # image/material deletion and restoration in the actual GUI process.
            with bpy.context.temp_override(area=area,region=window):
                bpy.ops.ed.undo_push(message='Survey baseline')
                bpy.ops.frelled.mapping_placeholder(action='DELETE')
                bpy.ops.ed.undo_push(message='Survey deleted')
                assert len(v.objects(bpy.context.scene))==1
                bpy.ops.ed.undo()
            assert len(v.objects(bpy.context.scene))==2
            report['undo_restores_maps']=True;phase=4;return 1
        if phase==4:
            with bpy.context.temp_override(area=area,region=window):bpy.ops.ed.redo()
            assert len(v.objects(bpy.context.scene))==1
            report['redo_deletes_map']=True
            (OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            bpy.ops.wm.quit_blender();return None
    except Exception:
        report['failure']=traceback.format_exc();print(report['failure'])
        (OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        bpy.ops.wm.quit_blender();return None
    return 1
bpy.app.timers.register(run,first_interval=2)
