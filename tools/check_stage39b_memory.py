"""Focused uncapped allocation, projection retention and preparation checks."""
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
    allocations=[]
    def accounted(*args,**kwargs):
        result=original(*args,**kwargs)
        result.scalar_bytes=256*1024**2
        allocations.append(result)
        return result
    # Actual data remains M33. Only the accounting is enlarged to exercise the
    # former per-window refusal/eviction, without a capacity stress cube.
    scene.frelled_encoding.renderer='EEVEE';gpu.Renderer=accounted
    scene.frelled_encoding.renderer='GPU'
    try:
        geometry.apply_projection(scene,'XY',True)
        for _ in range(60):
            yield .1
            if base.active(scene):break
        base.check('Preparation completes without navigation or driver redraws',base.active(scene))
        base.check('All projections are prepared above the former retention ceiling',
            len(gpu._entries)==3 and sum(e['renderer'].scalar_bytes for e in gpu._entries.values())==768*1024**2)
        base.check('Every projection is suppressed before the first rotation',
            all(gpu.MARKER in ob and ob.display_type=='BOUNDS' for _,ob in gpu.projection_objects(scene)))
        previous=[e['renderer'] for e in gpu._entries.values()]
        for projection in ('XZ','ZY','XY','ZY','XZ','XY'):
            geometry.apply_projection(scene,projection,True);yield from base.settle(scene)
        base.check('Repeated projection switches perform no scalar allocations',len(allocations)==3)
        base.check('Prepared projection buffers remain alive and reused',
            all(r.pages for r in previous) and {id(e['renderer']) for e in gpu._entries.values()}=={id(r) for r in previous})
        base.captures('uncapped-direct')
        scene.frelled_encoding.renderer='EEVEE'
        base.check('Switching to Eevee restores native display after uncapped allocation',
            not gpu._entries and all(gpu.MARKER not in o for o in scene.objects))
        attempts=[]
        def fail_later(*args,**kwargs):
            attempts.append(True)
            if len(attempts)==2:raise RuntimeError('Injected other-projection preparation failure')
            return original(*args,**kwargs)
        gpu.Renderer=fail_later;scene.frelled_encoding.renderer='GPU'
        for _ in range(40):
            yield .1
            if gpu.status(scene).startswith('Eevee:'):break
        yield from base.fallback(scene,'Other-projection preparation failure restores native drawing','failed')
        for projection in ('ZY','XZ','XY'):
            geometry.apply_projection(scene,projection,True);base.area.tag_redraw();yield .25
        base.check('Rotating after a preparation failure does not retry allocation',len(attempts)==2)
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
