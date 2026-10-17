"""Observe the embedded normal startup, without manually calling viewer setup."""
from pathlib import Path
import sys,json,traceback
import bpy
OUT=Path(__file__).resolve().parent
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
assert not bpy.context.preferences.use_preferences_save
import viewer
from viewer import runtime
report={'samples':[],'setup_calls':[]}
original=runtime.configure_timeline
def dimensions(window,area):
    return dict(area=area.height,regions={r.type:r.height for r in area.regions})
def view_state(window):
    a=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    space=a.spaces.active
    ui=next(r for r in a.regions if r.type=='UI')
    r=space.region_3d
    return dict(rotation=list(r.view_rotation),location=list(r.view_location),distance=r.view_distance,
                perspective=r.view_perspective,shading=space.shading.type,sidebar=space.show_region_ui,
                sidebar_width=ui.width,sidebar_alignment=ui.alignment,
                frame=window.scene.frame_current,editors=[a.ui_type for a in window.screen.areas])
def observe(window,area):
    before=dimensions(window,area)
    saved_view=view_state(window)
    polls={}
    for mode,arguments in (('window',dict(window=window)),
                           ('cleared',dict(window=window,area=None,region=None)),
                           ('screen',dict(window=window,screen=window.screen,area=None,region=None))):
        with bpy.context.temp_override(**arguments): polls[mode]=bpy.ops.screen.area_move.poll()
    report['polls']=polls
    try:
        result=original(window,area)
        after_view=view_state(window)
        report['setup_calls'].append(dict(before=before,result=result,after=dimensions(window,area),
                                         view_before=saved_view,view_after=after_view))
        assert saved_view==after_view,'Viewport/editor/frame settings changed during resize'
        return result
    except Exception:
        report['setup_calls'].append(dict(before=before,error=traceback.format_exc()))
        raise
runtime.configure_timeline=observe
phase=0
interactive='--' in sys.argv and 'click' in sys.argv[sys.argv.index('--')+1:]
def finish():
    (OUT/'checks.json').write_text(json.dumps(report,indent=2))
    print('NORMAL_STARTUP_CHECK',dict(passed=report.get('passed'),
          bodies=[s['regions']['WINDOW'] for s in report['samples']],
          frame_click=report.get('frame_click')),flush=True)
    bpy.ops.wm.quit_blender()
def sample():
    global phase
    window=bpy.context.window
    area=next(a for a in window.screen.areas if a.ui_type=='TIMELINE')
    report['samples'].append(dimensions(window,area))
    phase+=1
    if phase==8:
        bpy.ops.screen.screenshot(filepath=str(OUT/'normal-startup.png'))
        report['pending_resize_timer']=bpy.app.timers.is_registered(runtime.finish_timeline_layout) if hasattr(runtime,'finish_timeline_layout') else False
        report['passed']=not any('error' in c for c in report['setup_calls']) and dimensions(window,area)['regions']['WINDOW']>=58
        if interactive:
            region=next(r for r in area.regions if r.type=='WINDOW')
            x,_=region.view2d.view_to_region(53,0,clip=False)
            point=dict(x=region.x+x,y=region.y+22)
            report['click_point']=point
            keymap=bpy.context.window_manager.keyconfigs.user.keymaps['Dopesheet']
            item=next(k for k in keymap.keymap_items if k.active and k.idname=='anim.change_frame')
            event=dict(type=item.type,shift=bool(item.shift),ctrl=bool(item.ctrl),alt=bool(item.alt),oskey=bool(item.oskey))
            report['frame_click_binding']=event
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',**point)
            window.event_simulate(value='PRESS',**event,**point)
            window.event_simulate(value='RELEASE',**event,**point)
            return .5
        finish(); return None
    if phase==9:
        report['frame_click']=window.scene.frame_current
        report['passed']=report['passed'] and window.scene.frame_current==53
        bpy.ops.screen.screenshot(filepath=str(OUT/'frame-click.png'))
        finish(); return None
    return .5
bpy.app.timers.register(sample,first_interval=.1)
