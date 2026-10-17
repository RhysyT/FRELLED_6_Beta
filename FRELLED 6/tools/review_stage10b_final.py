"""Isolated visible check of the two-sided native panels and numeric controls."""
from pathlib import Path
import bpy, sys, json, traceback
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/stage10b/final-2026-10-13'
sys.path.insert(0,str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import runtime, modes, navigation, geometry, operations
viewer.register()
state={'step':0}; report={}
def check(name,value):
    assert value,name
    report[name]=True
def key(w,key):
    area=next(a for a in w.screen.areas if a.type=='VIEW_3D')
    x=area.x+area.width//2; y=area.y+area.height//2
    w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
    w.event_simulate(type=key,value='PRESS',x=x,y=y)
    w.event_simulate(type=key,value='RELEASE',x=x,y=y)
def tick():
    try:
        w=bpy.context.window_manager.windows[0]
        area=next(a for a in w.screen.areas if a.type=='VIEW_3D')
        tools=next(r for r in area.regions if r.type=='TOOLS')
        if state['step']==0:
            w.scene=next(s for s in bpy.data.scenes if s.get('frelled_dataset'))
            runtime.configure_view(area)
            modes.commit_mode(w.scene,'3D')
            region=next(r for r in area.regions if r.type=='WINDOW')
            with bpy.context.temp_override(window=w,area=area,region=region):
                bpy.ops.frelled.navigate(action='XY')
            runtime.material_view(w.scene)
            runtime.frame_cube(w.scene,(60,8,10))
            w.scene.frelled.independent_colours=True
            geometry.reset_live_range(w.scene)
            info=w.scene.frelled.id_properties_ui('live_low').as_dict()
            geometry.set_appearance(w.scene)
            info=w.scene.frelled.id_properties_ui('live_low').as_dict()
            state['a'],state['b']=info['min'],info['max']
            state['step']=1
            return 3
        if state['step']==1:
            x=tools.x; y=tools.y+tools.height//2
            state['drag']=(x,y)
            w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
            w.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
            state['step']=2
            return .5
        if state['step']==2:
            x,y=state['drag']
            w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x-330,y=y)
            state['step']=3
            return .5
        if state['step']==3:
            x,y=state['drag']
            w.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x-330,y=y)
            state['step']=4
            return 2
        p=w.scene.frelled; a=state['a'];b=state['b']
        if state['step']==4:
            check('right_panel_width',tools.width>=350 and tools.alignment=='RIGHT')
            check('left_stays_left',next(r for r in area.regions if r.type=='UI').alignment=='LEFT')
            key(w,'N');state['step']=5;return 1
        if state['step']==5:
            check('n_hides_only_right',not area.spaces.active.show_region_toolbar and area.spaces.active.show_region_ui)
            key(w,'N');state['step']=6;return 1
        if state['step']==6:
            check('n_restores_right',area.spaces.active.show_region_toolbar)
            key(w,'T');state['step']=7;return 1
        if state['step']==7:
            check('t_hides_only_left',not area.spaces.active.show_region_ui and area.spaces.active.show_region_toolbar)
            key(w,'T');state['step']=8;return 1
        if state['step']==8:
            check('t_restores_left',area.spaces.active.show_region_ui)
            p['live_low']=a;p['live_high']=b;geometry.set_appearance(w.scene)
            state['hovered']=False;state['step']=9;return 1
        if state['step'] in (9,13):
            # Display controls on this native 350-pixel fixture sidebar.
            left=next(r for r in area.regions if r.type=='UI')
            x=left.x+85;y=area.y+area.height-535
            state['slider_drag']=(x,y)
            state['slider_motion']=0
            if not state['hovered']:
                w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
                state['hovered']=True
                return .5
            w.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
            state['step']+=1;return .5
        if state['step'] in (10,14):
            state['slider_motion']+=1
            x,y=state['slider_drag'];target=x+15*state['slider_motion']
            w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=target,y=y)
            if state['slider_motion']==2:state['step']+=1
            return .5
        if state['step'] in (11,15):
            x,y=state['slider_drag'];w.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x+30,y=y)
            state['step']+=1;return 1
        if state['step']==12:
            state['wide_delta']=p['live_low']-a
            with bpy.context.temp_override(window=w,area=area):
                bpy.ops.screen.screenshot(filepath=str(OUT/'slider-wide.png'))
            p['live_low']=a;p['live_high']=a+1;geometry.set_appearance(w.scene)
            state['hovered']=False;state['step']=13;return 1
        if state['step']==16:
            state['fine_delta']=p['live_low']-a
            with bpy.context.temp_override(window=w,area=area):
                bpy.ops.screen.screenshot(filepath=str(OUT/'slider-fine.png'))
            check('native_drag_adapts',0<state['fine_delta']<state['wide_delta']/10)
            check('fine_min_inside_max',p['live_low']<p['live_high'])
            with bpy.context.temp_override(window=w,area=area):
                bpy.ops.screen.screenshot(filepath=str(OUT/'panels-final.png'))
            operations._synchronous=True;operations.message='Checking panel busy state'
            area.tag_redraw();state['step']=17;return 1
        if state['step']==17:
            with bpy.context.temp_override(window=w,area=area):
                bpy.ops.screen.screenshot(filepath=str(OUT/'panels-busy.png'))
            operations._synchronous=False;operations.message=''
            report['wide_delta']=state['wide_delta'];report['fine_delta']=state['fine_delta']
            report['range']=[a,b]
            (OUT/'gui-checks.json').write_text(json.dumps(report,indent=2))
        with bpy.context.temp_override(window=w,area=area):
            bpy.ops.screen.screenshot(filepath=str(OUT/'panels-probe.png'))
        (OUT/'panels-probe.json').write_text(json.dumps([(r.type,r.width,r.alignment) for r in area.regions]))
        viewer.unregister()
        bpy.ops.wm.quit_blender()
    except Exception:
        (OUT/'gui-state.json').write_text(json.dumps(state,indent=2))
        (OUT/'gui-failure.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick,first_interval=3)
