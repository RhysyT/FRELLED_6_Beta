"""Native busy controls and input isolation during renderer/shading switches."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import sys
import traceback

sys.dont_write_bytecode=True
import bpy
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import auto_data_levels,direct_gpu,encoding_controls,operations,projection_gpu,renderer_transition as transition,runtime,work_paths
OUT=work_paths.directory('renderer-transition')
checks=[]


def check(label,result):
    if not result:raise AssertionError(label)
    checks.append(label);print('PASS',label,flush=True)


def settle(scene):
    for _ in range(160):
        area.tag_redraw();yield .05
        if not transition.busy() and (scene.frelled_encoding.renderer=='EEVEE' or direct_gpu.status(scene)=='Direct GPU (limited occlusion)'):
            yield .1;return
    raise AssertionError((transition.busy(),direct_gpu.status(scene)))


def run():
    global area
    yield 1.
    scene=bpy.context.scene
    runtime.setup()
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    scene.frelled_encoding.renderer='GPU';scene.frelled.intensity_shading='ACCUMULATION'
    yield from settle(scene)
    panel=encoding_controls.FRELLED_PT_encoding
    bpy.utils.unregister_class(panel);panel.bl_options=set();bpy.utils.register_class(panel)
    for name in dir(bpy.types):
        cls=getattr(bpy.types,name)
        if isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and getattr(cls,'bl_category','')=='FITS Management' and cls!=panel:
            cls.poll=classmethod(lambda cls,context:False)
    next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Management'
    yield .2
    with bpy.context.temp_override(area=area,region=region):
        result=bpy.ops.frelled.viewport_renderer('EXEC_DEFAULT',renderer='EEVEE')
        check('Renderer switch starts modal lock',result=={'RUNNING_MODAL'} and transition.busy() and operations.busy())
        check('Target change is deferred until controls can paint',scene.frelled_encoding.renderer=='GPU')
        check('Renderer menu rejects overlapping operation',not encoding_controls.FRELLED_OT_viewport_renderer.poll(bpy.context))
        check('Shading menu rejects overlapping operation',not auto_data_levels.FRELLED_OT_intensity_shading.poll(bpy.context))
        for event_type in ('LEFTMOUSE','MIDDLEMOUSE','WHEELUPMOUSE','F3','A'):
            check(event_type+' is consumed during switch',transition._active.modal(bpy.context,SimpleNamespace(type=event_type))=={'RUNNING_MODAL'})
        from viewer import progress
        progress.draw_window()
        bpy.ops.screen.screenshot(filepath=str(OUT/'disabled.png'))
    yield from settle(scene)
    check('Eevee finishes and unlocks',scene.frelled_encoding.renderer=='EEVEE' and not operations.busy())
    with bpy.context.temp_override(area=area,region=region):
        bpy.ops.frelled.viewport_renderer('EXEC_DEFAULT',renderer='GPU')
    yield from settle(scene)
    check('GPU waits for cached projections and first draw',direct_gpu.status(scene)=='Direct GPU (limited occlusion)' and bool(direct_gpu._entries))
    for mode in ('MAXIMUM','MEDIAN','MAXIMUM','ACCUMULATION'):
        with bpy.context.temp_override(area=area,region=region):
            result=bpy.ops.frelled.intensity_shading('EXEC_DEFAULT',mode=mode)
            check(mode+' starts interface lock',result=={'RUNNING_MODAL'} and operations.busy())
        yield from settle(scene)
        check(mode+' completes and unlocks',scene.frelled.intensity_shading==mode and not operations.busy())
    with bpy.context.temp_override(area=area,region=region):
        bpy.ops.frelled.intensity_shading('EXEC_DEFAULT',mode='MAXIMUM')
        result=transition._active.modal(bpy.context,SimpleNamespace(type='ESC'))
        check('Escape before application cancels cleanly',result=={'CANCELLED'} and not transition.busy() and scene.frelled.intensity_shading=='ACCUMULATION')
    yield .1
    # A Python preparation failure must release the input guard before its popup.
    original=direct_gpu.prepare
    def failing(context,*args,**kwargs):
        if context.scene.frelled.intensity_shading=='MAXIMUM':raise ValueError('Injected transition failure')
        return original(context,*args,**kwargs)
    direct_gpu.prepare=failing
    with bpy.context.temp_override(area=area,region=region):
        bpy.ops.frelled.intensity_shading('EXEC_DEFAULT',mode='MAXIMUM')
    for _ in range(100):
        yield .02
        if not transition.busy():break
    direct_gpu.prepare=original
    request=direct_gpu._pending_fallbacks.get(scene.as_pointer())
    check('Failure releases lock for confirmation',not transition.busy() and request is not None)
    direct_gpu.resolve_fallback(scene,request['id'],False)
    yield from settle(scene)
    check('Failure rollback remains usable',scene.frelled.intensity_shading=='ACCUMULATION' and not operations.busy())
    with bpy.context.temp_override(area=area,region=region):
        bpy.ops.frelled.intensity_shading('EXEC_DEFAULT',mode='MAXIMUM')
        transition.cancel()
    check('Load/unregister cancellation releases resources',not transition.busy() and not operations.busy())
    yield .1
    previous_message=operations.message
    def failed_timer(*args,**kwargs):raise RuntimeError('Injected timer setup failure')
    dummy=type('TransitionSetupCheck',(transition.Transition,),{})()
    fake_context=SimpleNamespace(scene=scene,window=bpy.context.window,
        window_manager=SimpleNamespace(event_timer_add=failed_timer))
    try:
        dummy.start_transition(fake_context,method='MAXIMUM')
    except RuntimeError as exc:
        check('Setup failure clears busy state and message',str(exc)=='Injected timer setup failure' and not operations.busy() and operations.message==previous_message)
    else:raise AssertionError('Expected injected setup failure')
    ordinary=bpy.data.scenes.new('Ordinary Blender scene check')
    check('Transition operators remain scoped to FRELLED',not transition.Transition.poll(SimpleNamespace(scene=ordinary)))
    bpy.data.scenes.remove(ordinary)
    check('Median warning is present verbatim',projection_gpu.ITEMS[4][2].endswith('Warning : can be much slower than the other shaders.'))
    bpy.ops.screen.screenshot(filepath=str(OUT/'enabled.png'))
    (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2),encoding='utf-8')
    print('RENDERER_TRANSITION_DONE',len(checks),flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:return next(flow)
    except StopIteration:return None
    except Exception:
        error=traceback.format_exc();print(error,flush=True)
        (OUT/'failure.txt').write_text(error,encoding='utf-8')
        transition.cancel();bpy.ops.wm.quit_blender();return None


if __name__=='__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save=False
    flow=run();bpy.app.timers.register(tick,first_interval=.5)
