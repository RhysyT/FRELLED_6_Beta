"""Paired, synchronised M33 timing of the existing demo. No viewer changes."""
import json
from pathlib import Path
import statistics
import sys
import time
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode=True
import bpy
import gpu
from mathutils import Euler,Matrix,Vector

REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'FRELLED 6'),str(REPO/'tools')]
from viewer import work_paths
import projection_probe as probe

OUT=work_paths.directory('projection-cost')
started=False
handle=None
records=[]


def flush():
    (OUT/'timings.json').write_text(json.dumps(dict(records=records),indent=2),encoding='utf-8')


def fence(target):
    # One pixel forces completion without reading the full projected image.
    with target.bind():
        gpu.state.active_framebuffer_get().read_color(0,0,1,1,4,0,'FLOAT')


def measure():
    global started
    if started: return
    started=True
    try:
        scene=bpy.context.scene
        scene.projection_settings.paused=True
        codes,valid,encoding=probe.unpack()
        renderer=probe.Renderer(codes,valid,encoding)
        opaque=probe.OpaqueDepth()
        ranges=json.loads(scene['projection_ranges'])
        model=probe.model_matrix(codes.shape)
        objects=list(bpy.data.collections['Occlusion examples (Sky view order)'].objects)
        original={o.name:o.location.copy() for o in objects}
        original_hidden={o.name:o.hide_get() for o in objects}
        hardware=dict(renderer=gpu.platform.renderer_get(),vendor=gpu.platform.vendor_get(),
            version=gpu.platform.version_get(),blender=bpy.app.version_string)
        modes=probe.MODES
        for view,angles in [('SKY',(1.57079632679,0,0)),('OBLIQUE',(1.12,-.25,.65))]:
            rotation=Euler(angles,'XYZ').to_matrix().to_4x4()
            vp=Matrix.Diagonal((1/260,1/215,-1/2000,1)) @ rotation.inverted()
            inverse=(vp @ model).inverted()
            context=SimpleNamespace(view_layer=bpy.context.view_layer,space_data=bpy.context.space_data,
                region_data=SimpleNamespace(perspective_matrix=vp),
                evaluated_depsgraph_get=bpy.context.evaluated_depsgraph_get)
            for width,height in [(512,384),(1024,768)]:
                for scenario in ('demo','behind','empty'):
                    for ob in objects:
                        ob.hide_set(scenario=='empty')
                        ob.location=original[ob.name]
                        if scenario=='behind':
                            ob.location+=rotation @ Vector((0,0,-600))
                    bpy.context.view_layer.update()
                    # Restrict the additional isolation cases to representative
                    # simple/heavy modes and the default-resolution target.
                    selected=modes if scenario=='demo' else ('MAXIMUM','MEDIAN')
                    if scenario!='demo' and width!=512: continue
                    for mode in selected:
                        def draw(enabled):
                            depth=opaque.render(context,width,height) if enabled else None
                            target=renderer.offscreen(width,height,inverse,mode,limits=ranges[mode],
                                colour=1,depth_texture=depth)
                            fence(target)
                        for _ in range(3):
                            draw(False); draw(True)
                        off,on,differences=[],[],[]
                        for repeat in range(12):
                            values={}
                            for enabled in ((False,True) if repeat%2==0 else (True,False)):
                                start=time.perf_counter(); draw(enabled)
                                values[enabled]=(time.perf_counter()-start)*1000
                            off.append(values[False]); on.append(values[True])
                            differences.append(values[True]-values[False])
                        a,b=statistics.median(off),statistics.median(on)
                        record=dict(view=view,pixels=[width,height],scenario=scenario,mode=mode,
                            off_ms=a,on_ms=b,paired_difference_ms=statistics.median(differences),
                            median_change_percent=(b/a-1)*100,off_samples_ms=off,on_samples_ms=on)
                        records.append(record); flush()
                        print('TIMING '+json.dumps({k:v for k,v in record.items() if not k.endswith('samples_ms')}),flush=True)
                # Restore demo objects for an isolated cached/cold depth-pass cost.
                for ob in objects:
                    ob.hide_set(False); ob.location=original[ob.name]
                bpy.context.view_layer.update()
                cached,cold=[],[]
                for repeat in range(16):
                    if repeat%2: opaque.meshes.clear()
                    start=time.perf_counter(); opaque.render(context,width,height)
                    with opaque.framebuffer.bind():
                        opaque.framebuffer.read_depth(0,0,1,1)
                    elapsed=(time.perf_counter()-start)*1000
                    (cold if repeat%2 else cached).append(elapsed)
                records.append(dict(view=view,pixels=[width,height],scenario='depth-only',
                    cached_ms=statistics.median(cached[1:]),cold_ms=statistics.median(cold),
                    cached_samples_ms=cached,cold_samples_ms=cold))
                flush()
        for ob in objects:
            ob.location=original[ob.name]; ob.hide_set(original_hidden[ob.name])
        renderer.close_target()
        report=dict(hardware=hardware,repeats=12,warmup_pairs=3,records=records,
            method='Paired alternating order; one-pixel framebuffer readback per frame. Excludes native scene drawing and final composition.',
            source_blend=bpy.data.filepath)
        (OUT/'timings.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('PROJECTION_TIMINGS_DONE '+str(len(records)),flush=True)
        bpy.app.timers.register(finish,first_interval=.2)
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
        traceback.print_exc()
        bpy.app.timers.register(finish,first_interval=.2)


def finish():
    bpy.types.SpaceView3D.draw_handler_remove(handle,'WINDOW')
    module=bpy.app.driver_namespace.get(probe.KEY)
    if module: module['cleanup']()
    bpy.ops.wm.quit_blender()


if __name__=='__main__':
    handle=bpy.types.SpaceView3D.draw_handler_add(measure,(),'WINDOW','POST_PIXEL')
