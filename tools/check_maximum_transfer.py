"""Production Maximum transfer controls and automatic levels on retained M33."""
import json
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
import bpy
REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'FRELLED 6'),str(REPO/'tools')]
from viewer import auto_data_levels,direct_gpu,geometry,runtime,work_paths
import check_intensity_shading as reference
OUT=work_paths.directory('maximum-transfer')
checks=[]


def run():
    yield 1.
    scene=bpy.context.scene
    runtime.setup()
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    scene.frelled_encoding.renderer='GPU'
    p=scene.frelled
    p.intensity_shading='MAXIMUM'
    for _ in range(80):
        area.tag_redraw();yield .1
        if direct_gpu.status(scene)=='Direct GPU (limited occlusion)' and direct_gpu._entries:break
    else:raise AssertionError(direct_gpu.status(scene))
    for scenario in ('saved','independent colour and opacity','brightness contrast tint and clipping'):
        if scenario!='saved':
            p.independent_colours=True
            p.live_low=.02;p.live_high=.7;p.colour_low=.05;p.colour_high=.8
            p.log_scale=True;p.colour_log=False
        if scenario.startswith('brightness'):
            p.brightness=.1;p.contrast=1.3;p.opacity=.4;p.clip_alpha=.02
            p.affect_transparency=True;p.base_colour=(.8,.7,1)
        geometry.set_appearance(scene)
        with bpy.context.temp_override(area=area,region=region):
            reference.appearance_check(scene,bpy.context,'MAXIMUM')
        checks.append(scenario)
    with bpy.context.temp_override(area=area,region=region):
        assert bpy.ops.frelled.auto_data_levels()=={'FINISHED'}
    assert p['live_low']==p['colour_low'] and p['live_high']==p['colour_high']
    checks.append('Maximum automatic levels still update both ranges')
    direct_gpu.clear_scene(scene)
    assert not direct_gpu._entries and not direct_gpu._suppressed
    checks.append('Maximum resources and suppression cleared')
    (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2),encoding='utf-8')
    print('MAXIMUM_TRANSFER_DONE',len(checks),flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:return next(flow)
    except StopIteration:return None
    except Exception:
        error=traceback.format_exc();print(error,flush=True)
        (OUT/'failure.txt').write_text(error,encoding='utf-8')
        bpy.ops.wm.quit_blender();return None


if __name__=='__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save=False
    flow=run();bpy.app.timers.register(tick,first_interval=.5)
