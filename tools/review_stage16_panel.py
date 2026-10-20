"""Show just Stage 16 after native panels have drawn, using an isolated saved viewer."""
import json
from pathlib import Path
import sys
import traceback
import bpy

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
args=sys.argv[sys.argv.index('--')+1:]
if '--contained' in args and sys.stdin.readline().strip()!='FRELLED_START':raise RuntimeError('Unowned check')
fixture,out=Path(args[0]),Path(args[1])
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.filepaths.temporary_directory=str(out/'temp')
import viewer
from viewer import display_animation,runtime
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(fixture),use_scripts=True)
state={'step':0}


def tick():
    try:
        window=bpy.context.window_manager.windows[0]
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        with bpy.context.temp_override(window=window,area=area,region=region):
            if state['step']==0:
                for name in dir(bpy.types):
                    cls=getattr(bpy.types,name)
                    if isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and getattr(cls,'bl_category','')=='FITS Figures' and name.startswith('FRELLED_PT') and cls.is_registered:
                        bpy.utils.unregister_class(cls)
                cls=display_animation.FRELLED_PT_display_animation
                cls.bl_options=set();bpy.utils.register_class(cls)
                area.spaces.active.show_region_ui=True
                area.spaces.active.show_region_toolbar=False
            elif state['step']==1:
                ui=next(r for r in area.regions if r.type=='UI')
                ui.active_panel_category='FITS Figures'
            elif state['step']==2:
                bpy.ops.screen.screenshot(filepath=str(out/'stage16-panel.png'))
                (out/'panel-state.json').write_text(json.dumps(dict(
                    shown=area.spaces.active.show_region_ui,
                    regions=[dict(type=r.type,width=r.width,alignment=r.alignment) for r in area.regions],
                    category=next(r for r in area.regions if r.type=='UI').active_panel_category)))
                from viewer import figure_export
                scene=window.scene
                state['dataset']=scene.get('frelled_dataset')
                cam=figure_export.selected_camera(bpy.context)
                if cam is None:
                    cam=figure_export.cameras(scene)[0]
                    for ob in scene.objects:ob.select_set(False)
                    cam.select_set(True);window.view_layer.objects.active=cam
                cam.data.frelled_animation.filepath=str(out/'gui-run.png')
                with bpy.context.temp_override(window=window,area=area,region=region):
                    assert bpy.ops.frelled.run_display_animation()=={'FINISHED'}
                assert display_animation.active is not None
            elif state['step']==3:
                assert display_animation.active is not None
                bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                bpy.ops.screen.screenshot(filepath=str(out/'stage16-cancel.png'))
                with bpy.context.temp_override(window=window,area=area,region=region):
                    assert bpy.ops.frelled.cancel_display_animation()=={'FINISHED'}
                assert display_animation.active is None
                assert window.scene.get('frelled_dataset')==state['dataset']
                (out/'native-run-cancel.json').write_text(json.dumps(dict(success=True)))
                bpy.ops.wm.quit_blender();return None
        state['step']+=1
        return 1.
    except Exception:
        (out/'panel-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender();return None


bpy.app.timers.register(tick,first_interval=1.)
