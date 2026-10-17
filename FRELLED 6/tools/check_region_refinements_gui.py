"""Isolated actual panel/RGB popup, mouse selection and RMB-drag checks."""
from pathlib import Path
import sys,json,time,traceback
import bpy
from mathutils import Euler
from bpy_extras.view3d_utils import location_3d_to_region_2d
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/region-refinements/gui';OUT.mkdir(parents=True,exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref();raise SystemExit
import viewer
from viewer import regions as r,analysis,navigation,modes,runtime
analysis.FRELLED_PT_analysis_files.bl_options={'DEFAULT_CLOSED'}
analysis.FRELLED_PT_analysis_coordinates.bl_options={'DEFAULT_CLOSED'}
navigation.FRELLED_PT_navigation.bl_options={'DEFAULT_CLOSED'}
bpy.ops.wm.open_mainfile(filepath=str(OUT.parent/'Saved regions.blend'),use_scripts=True)
assert not bpy.app.autoexec_fail
report={'trusted_reopen_no_warning':True,'config':bpy.utils.user_resource('CONFIG')}
phase=0;started=time.monotonic();xy=None;original=None

def event(kind,value='NOTHING',x=None,y=None):
    bpy.context.window.event_simulate(type=kind,value=value,x=int(x or xy[0]),y=int(y or xy[1]))

def run():
    global phase,xy,original
    try:
        assert time.monotonic()-started<100
        s=bpy.context.scene;p=s.frelled_regions
        area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        region=next(reg for reg in area.regions if reg.type=='WINDOW')
        if phase==0:
            bpy.ops.preferences.keyconfig_activate(filepath=str(ROOT.parent/'blender-5.2.1-windows-x64/5.2/scripts/presets/keyconfig/Blender_27x.py'))
            runtime.setup()
            for ob in list(r.regions(s)):r.remove(ob)
            modes.request_mode(s,'2D')
            while modes.active_build:modes.poll()
            modes.project(s,'XY');s.frame_set(2)
            p.shape='CUBOID';p.prefix='Visible';p.colour=(0,0,0)
            s.cursor.location=(150,80,135)
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.frelled.region(action='ADD')
                bpy.context.object.scale=(12,12,12)
                p.prefix='OffSlice';s.cursor.location=(240,180,135)
                bpy.ops.frelled.region(action='ADD')
            cube=bpy.data.objects['Visible_001'];cube.select_set(True)
            bpy.context.view_layer.objects.active=cube
            space=area.spaces.active
            space.shading.type='MATERIAL'
            space.region_3d.view_rotation=Euler((1.57079632679,0,0),'XYZ').to_quaternion()
            space.region_3d.view_location=(150,80,135);space.region_3d.view_distance=480
            space.region_3d.view_perspective='ORTHO'
            phase=1;return 3
        if phase==1:
            next(reg for reg in area.regions if reg.type=='UI').active_panel_category='FITS Analysis'
            phase=2;return 3
        if phase==2:
            cube=bpy.data.objects['Visible_001']
            assert not cube.hide_get() and bpy.data.objects['OffSlice_001'].hide_get()
            assert bpy.context.preferences.view.show_statusbar_stats and area.spaces.active.overlay.show_text
            bpy.ops.screen.screenshot(filepath=str(OUT/'compact-regions.png'))
            report['statistics_and_text']=True
            point=location_3d_to_region_2d(region,area.spaces.active.region_3d,cube.location)
            xy=(region.x+point.x,region.y+point.y)
            original=tuple(cube.location)
            for ob in bpy.context.selected_objects:ob.select_set(False)
            event('MOUSEMOVE');phase=3;return .3
        if phase==3:
            event('RIGHTMOUSE','PRESS');phase=4;return .3
        if phase==4:
            event('MOUSEMOVE',x=xy[0]+65,y=xy[1]+40);phase=5;return .5
        if phase==5:
            event('RIGHTMOUSE','RELEASE',x=xy[0]+65,y=xy[1]+40);phase=6;return .5
        if phase==6:
            cube=bpy.data.objects['Visible_001']
            assert tuple(cube.location)==original, (original,tuple(cube.location))
            assert cube.select_get(), 'Mouse did not select the region through FITS'
            report['RMB_drag_does_not_move']=True
            report['mouse_selects_region_with_FITS_visible']=True
            keys=[]
            for cfg in bpy.context.window_manager.keyconfigs:
                for km in cfg.keymaps:
                    for item in km.keymap_items:
                        if item.idname=='frelled.ignore_region_drag':keys.append((cfg.name,km.name,item.active))
            report['drag_guards']=keys
            # Native picker interaction is now covered by check_native_colour_gui.py.
            phase=7;return 3
        if phase==7:
            bpy.ops.screen.screenshot(filepath=str(OUT/'native-swatch-layout.png'))
            (OUT/'checks.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender();return None
    except Exception:
        report['failure']=traceback.format_exc();print(report['failure'])
        (OUT/'checks.json').write_text(json.dumps(report,indent=2))
        bpy.ops.wm.quit_blender();return None
    return .5
bpy.app.timers.register(run,first_interval=2)
