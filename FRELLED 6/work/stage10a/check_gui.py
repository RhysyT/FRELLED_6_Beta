"""Bounded cosmetic review in an isolated config, without saving a user blend."""
from pathlib import Path
import sys, json, traceback, time
import bpy

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
sys.path.insert(0,str(ROOT))
import viewer
from viewer import ui, runtime, catalogue_queries as q

ui.FRELLED_PT_velocity.bl_options=set()
ui.FRELLED_PT_heightfields.bl_options=set()
ui.FRELLED_PT_loading.bl_options={'DEFAULT_CLOSED'}
for module in (viewer.navigation,viewer.regions,viewer.mapping,viewer.surveys,
               viewer.queries,viewer.query_import,viewer.fits_export,viewer.spectrum_ui):
    for cls in module.CLASSES:
        if issubclass(cls,bpy.types.Panel): cls.bl_options={'DEFAULT_CLOSED'}
viewer.register()
scene=bpy.context.scene
scene['frelled_viewer']=True
phase=0
report={}
started=time.monotonic()
close_calls=0
original_close=q.FRELLED_OT_catalogue_close.execute
def close(self,context):
    global close_calls
    close_calls+=1
    return original_close(self,context)
# Re-register this one operator to install the capture callback.
bpy.utils.unregister_class(q.FRELLED_OT_catalogue_close)
q.FRELLED_OT_catalogue_close.execute=close
bpy.utils.register_class(q.FRELLED_OT_catalogue_close)

def capture(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))

def key(name):
    bpy.context.window.event_simulate(type=name,value='PRESS')
    bpy.context.window.event_simulate(type=name,value='RELEASE')

def step():
    global phase
    try:
        assert time.monotonic()-started<180,'GUI review timed out'
        window=bpy.context.window
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        sidebar=next(r for r in area.regions if r.type=='UI')
        if phase==0:
            runtime.setup()
            timeline=next(a for a in window.screen.areas if a.ui_type=='TIMELINE')
            # Exercise the requested minimum on a header-only timeline.
            with bpy.context.temp_override(window=window,area=timeline):
                bpy.ops.screen.area_move(x=timeline.x+timeline.width//2,y=timeline.y+timeline.height,delta=-1000)
            phase=1; return .6
        if phase==1:
            timeline=next(a for a in window.screen.areas if a.ui_type=='TIMELINE')
            report['timeline_before']=next(r.height for r in timeline.regions if r.type=='WINDOW')
            runtime.configure_timeline(window,timeline)
            phase=2; return 1
        if phase==2:
            timeline=next(a for a in window.screen.areas if a.ui_type=='TIMELINE')
            report['timeline_after']=next(r.height for r in timeline.regions if r.type=='WINDOW')
            assert report['timeline_after']>=round(20*bpy.context.preferences.system.ui_scale)
            sidebar.active_panel_category='FITS Display'
            phase=3; return 1
        if phase==3:
            capture('display-3d')
            scene['frelled_mode']='2D'
            area.tag_redraw()
            phase=4; return .7
        if phase==4:
            capture('display-2d')
            sidebar.active_panel_category='FITS Analysis'
            phase=5; return .7
        if phase==5:
            capture('analysis')
            p=scene.frelled_catalogues
            p.tab='CATALOGUE'; p.show_columns=False; p.show_mapping=False
            scene.frelled_queries.fov=12.5
            with bpy.context.temp_override(window=window,area=area,region=next(r for r in area.regions if r.type=='WINDOW')):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            phase=6; return 1
        if phase==6:
            capture('query')
            report['popup_regions']=[dict(x=r.x,y=r.y,width=r.width,height=r.height) for r in q._DIALOG_REGIONS.values()]
            (OUT/'ready.json').write_text(json.dumps(report,indent=2))
            phase=7; return .5
        if phase==7:
            action=OUT/'action.json'
            if not action.exists(): return .5
            point=json.loads(action.read_text())
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=point['x'],y=point['y'])
            phase=8; return 5
        if phase==8:
            capture('close-tooltip')
            point=json.loads((OUT/'action.json').read_text())
            window.event_simulate(type='LEFTMOUSE',value='PRESS',x=point['x'],y=point['y'])
            window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=point['x'],y=point['y'])
            phase=9; return 1
        if phase==9:
            assert close_calls==1,close_calls
            assert not q._DIALOG_REGIONS
            assert scene.frelled_queries.fov==12.5
            capture('query-closed')
            with bpy.context.temp_override(window=window,area=area,region=next(r for r in area.regions if r.type=='WINDOW')):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            phase=10; return 1
        if phase==10:
            key('RET'); phase=11; return .7
        if phase==11:
            assert close_calls==2 and not q._DIALOG_REGIONS
            assert scene.frelled_queries.fov==12.5
            with bpy.context.temp_override(window=window,area=area,region=next(r for r in area.regions if r.type=='WINDOW')):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            phase=12; return 1
        if phase==12:
            key('ESC'); phase=13; return .7
        if phase==13:
            assert close_calls==2 and not q._DIALOG_REGIONS
            assert scene.frelled_queries.fov==12.5
            report.update(close_click=True,close_enter=True,close_escape=True,settings_retained=True,
                          filtered_panels=len(viewer._panel_polls),isolated_config=bpy.utils.user_resource('CONFIG'))
            (OUT/'checks.json').write_text(json.dumps(report,indent=2))
            print('STAGE10A_GUI_OK',report,flush=True)
            bpy.ops.wm.quit_blender(); return None
    except Exception:
        report['failure']=traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report,indent=2))
        print(report['failure'],flush=True)
        bpy.ops.wm.quit_blender(); return None
    return .5

bpy.app.timers.register(step,first_interval=2)
