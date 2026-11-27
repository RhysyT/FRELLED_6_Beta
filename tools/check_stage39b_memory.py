"""Focused uncapped scalar allocation and soft cache-retention checks."""
import os
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'tools'))
import check_stage39b as base
from check_stage39b import bpy,gpu,geometry,runtime
from viewer import slice_gpu


def scenario():
    yield 1.
    runtime.setup()
    for fn in (runtime.tick,runtime.setup):
        if bpy.app.timers.is_registered(fn):bpy.app.timers.unregister(fn)
    scene=bpy.context.scene
    base.area=next(a for a in bpy.context.window.screen.areas if a.type=='VIEW_3D')
    base.area.spaces.active.region_3d.use_clip_planes=False
    pages=slice_gpu.layout(512,512,513,4096)
    size=sum(c*r*512*512*4 for _,_,c,r in pages)
    base.check('Default layout accepts 513 MiB of scalar pages without allocating the data',
               size==513*1024**2 and sum(n for _,n,_,_ in pages)==513)
    base.check('Wide slices can use the actual hardware dimension range',bool(slice_gpu.layout(6000,100,1,16384)))
    try:slice_gpu.layout(6000,100,1,4096)
    except ValueError:base.check('Hardware dimension refusal remains',True)
    else:base.check('Hardware dimension refusal remains',False)
    original=gpu.Renderer
    def accounted(*args,**kwargs):
        result=original(*args,**kwargs)
        result.scalar_bytes=256*1024**2
        return result
    # Actual data remains M33. Only the accounting is enlarged to exercise the
    # former per-window refusal and eviction, without a capacity stress cube.
    scene.frelled_encoding.renderer='EEVEE';gpu.Renderer=accounted
    scene.frelled_encoding.renderer='GPU'
    try:
        geometry.apply_projection(scene,'XY',True);yield from base.settle(scene)
        base.check('An active projection can exceed the cache retention target',
            sum(e['renderer'].scalar_bytes for e in gpu._entries.values())>gpu.CACHE_BUDGET)
        previous=[e['renderer'] for e in gpu._entries.values()]
        geometry.apply_projection(scene,'XZ',True);yield from base.settle(scene)
        base.check('Inactive oversized projection is evicted instead of refusing the next view',
            all(not r.pages for r in previous) and len(gpu._entries)==1)
        base.captures('uncapped-direct')
        scene.frelled_encoding.renderer='EEVEE'
        base.check('Switching to Eevee restores native display after uncapped allocation',
            not gpu._entries and all(gpu.MARKER not in o for o in scene.objects))
    finally:
        gpu.Renderer=original


assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
bpy.ops.wm.open_mainfile(filepath=str(REPO.parent/'Beta Release Testing/G39/b3/w/stage39b/Project/direct.blend'),use_scripts=True)
sequence=scenario()


def tick():
    try:return next(sequence)
    except StopIteration:base.finish();return None
    except BaseException:
        error=traceback.format_exc();traceback.print_exc();base.finish(error);return None


bpy.app.timers.register(tick,first_interval=.5,persistent=True)
