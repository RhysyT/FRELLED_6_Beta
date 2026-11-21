"""Inspect native dialog dimensions and exercise its preferred action."""
import json
import os
from pathlib import Path
import sys
import traceback
import bpy
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths,runtime,project_management
OUT=work_paths.directory('gui');metrics=[]
bpy.context.preferences.use_preferences_save=False;bpy.context.preferences.view.show_splash=False
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=True)
original=project_management.FRELLED_OT_storage_warning.draw
def draw(self,context):
    popup=context.region_popup
    metrics.append(dict(ui_scale=context.preferences.system.ui_scale,
        pixel_size=context.preferences.system.pixel_size,widget_points=context.preferences.ui_styles[0].widget.points,
        region_type=context.region.type if context.region else None,region_width=context.region.width if context.region else None,
        popup_width=popup.width if popup else None))
    return original(self,context)
project_management.FRELLED_OT_storage_warning.draw=draw
api={name:{p.identifier:dict(type=p.type,description=p.description) for p in bpy.types.UILayout.bl_rna.functions[name].parameters}
     for name in ('template_popup_confirm',)}
(OUT/'api.json').write_text(json.dumps(api,indent=2)+'\n')
def scenario():
    yield 2.
    window=bpy.context.window;area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    for event in (dict(type='MOUSEMOVE',value='NOTHING'),dict(type='LEFTMOUSE',value='PRESS'),
                  dict(type='LEFTMOUSE',value='RELEASE')):
        window.event_simulate(x=45,y=window.height-14,**event);yield .2
    window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=100,y=window.height-177);yield .6
    bpy.ops.screen.screenshot(filepath=str(OUT/'file-menu-hover.png'))
    window.event_simulate(type='ESC',value='PRESS');yield .2
    window.event_simulate(type='ESC',value='RELEASE');yield .2
    with bpy.context.temp_override(window=window,area=area):
        bpy.ops.frelled.storage_warning('INVOKE_DEFAULT',measured='750.0 MB')
    yield 1.
    bpy.ops.screen.screenshot(filepath=str(OUT/'storage-notification.png'))
    (OUT/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
    window.event_simulate(type='RET',value='PRESS');yield .2
    window.event_simulate(type='RET',value='RELEASE');yield 1.
    sidebar=next(r for r in area.regions if r.type=='UI')
    assert sidebar.active_panel_category=='FITS Management'
    bpy.ops.screen.screenshot(filepath=str(OUT/'notification-dismissed.png'))
    sidebar.active_panel_category='FITS Display'
    with bpy.context.temp_override(window=window,area=area):
        bpy.ops.frelled.storage_warning('INVOKE_DEFAULT',measured='750.0 MB',suppress=True)
    yield .5
    window.event_simulate(type='ESC',value='PRESS');yield .2
    window.event_simulate(type='ESC',value='RELEASE');yield .5
    assert sidebar.active_panel_category=='FITS Display'
    assert not project_management.repository.settings()['enabled']
    (OUT/'checks.json').write_text(json.dumps(dict(passed=True,checks=['Native confirmation opens management',
        'Close retains selected suppression and does not open management']),indent=2)+'\n')
    bpy.ops.wm.quit_blender()
steps=scenario()
def tick():
    try:return next(steps)
    except StopIteration:return None
    except BaseException:
        (OUT/'checks.json').write_text(json.dumps(dict(passed=False,error=traceback.format_exc()),indent=2)+'\n')
        traceback.print_exc();bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=.5)
