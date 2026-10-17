"""Disposable region panel/wire/selection/conflict-dialog inspection."""
from pathlib import Path
import sys, json, traceback, time
import bpy
from mathutils import Euler
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/regions/gui';OUT.mkdir(parents=True,exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref(); raise SystemExit
import viewer
from viewer import regions as r, analysis, navigation, runtime
analysis.FRELLED_PT_analysis_files.bl_options={'DEFAULT_CLOSED'}
analysis.FRELLED_PT_analysis_coordinates.bl_options={'DEFAULT_CLOSED'}
navigation.FRELLED_PT_navigation.bl_options={'DEFAULT_CLOSED'}
viewer.register()
phase=0; started=time.monotonic(); report={}

def run():
    global phase
    try:
        assert time.monotonic()-started < 100
        s=bpy.context.scene; p=s.frelled_regions
        area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        if phase==0:
            s['frelled_viewer']=True
            for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
            runtime.setup();s.view_settings.view_transform='Standard'
            s.frelled.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
            with bpy.context.temp_override(area=area,region=region):
                for shape,x in [('CUBOID',-6),('SPHERE',0),('MONKEY',6)]:
                    p.shape=shape;p.prefix=shape.title();s.cursor.location=(x,0,0)
                    bpy.ops.frelled.region(action='ADD')
                    bpy.context.object.rotation_euler=(.2,.1,.3)
                for ob in r.regions(s):ob.select_set(True)
                p.colour=(.1,.65,.25)
                bpy.ops.frelled.region(action='WIRE')
            space=area.spaces.active;space.shading.type='MATERIAL'
            assert space.shading.wireframe_color_type=='OBJECT'
            s.world.use_nodes=True
            s.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(0,0,0,1)
            space.region_3d.view_rotation=Euler((1.3,0,.15),'XYZ').to_quaternion()
            space.region_3d.view_location=(0,0,0);space.region_3d.view_distance=28
            space.region_3d.view_perspective='ORTHO'
            s.cursor.location=(0,0,-5)
            phase=1;return 3
        if phase==1:
            next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
            phase=2;return 3
        if phase==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'wire-selected.png'))
            for ob in bpy.context.selected_objects:ob.select_set(False)
            phase=3;return 2
        if phase==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'wire-unselected.png'))
            for ob in r.regions(s):ob.select_set(True)
            with bpy.context.temp_override(area=area,region=region):bpy.ops.frelled.region(action='SOLID')
            phase=4;return 2
        if phase==4:
            bpy.ops.screen.screenshot(filepath=str(OUT/'solid-selected.png'))
            with bpy.context.temp_override(area=area,region=region):
                names={ob.name for ob in r.regions(s)}
                bpy.ops.ed.undo_push(message='Before region add')
                assert bpy.ops.frelled.region(action='ADD')=={'FINISHED'}
                bpy.ops.ed.undo_push(message='After region add')
                bpy.ops.ed.undo()
                s=bpy.context.scene
                assert {ob.name for ob in r.regions(s)}==names
                bpy.ops.ed.redo()
                s=bpy.context.scene
                assert len(r.regions(s))==len(names)+1
                bpy.ops.ed.undo()
                s=bpy.context.scene
                report['undo_redo_region_geometry']=True
            records=[r.pixel_record(s,ob) for ob in r.regions(s)]
            payload=json.dumps([(n,sh,c,p.tolist(),b.tolist()) for n,sh,c,p,b in records])
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.frelled.region_conflicts('INVOKE_DEFAULT',payload=payload)
            phase=5;return 3
        if phase==5:
            bpy.ops.screen.screenshot(filepath=str(OUT/'conflicts.png'))
            report['isolated_config']=bpy.utils.user_resource('CONFIG')
            report['preferences_autosave_disabled']=not bpy.context.preferences.use_preferences_save
            report['objects']=[(ob.name,len(ob.data.vertices),len(ob.data.polygons)) for ob in r.regions(s)]
            (OUT/'checks.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender();return None
    except Exception:
        report['failure']=traceback.format_exc();print(report['failure'])
        (OUT/'checks.json').write_text(json.dumps(report,indent=2))
        bpy.ops.wm.quit_blender();return None
    return .5
bpy.app.timers.register(run,first_interval=2)
