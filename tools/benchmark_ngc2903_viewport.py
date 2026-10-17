"""Visible-window, forced orbit redraw throughput; never save any scene.

Each timed frame changes the actual 3D viewport then draws/swaps the window.
This measures synchronous whole-window redraw throughput, not mouse-input FPS.
"""
import bpy
import gpu
import argparse
import sys
import json
import math
import time
import runpy
import subprocess
from pathlib import Path
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('--frames', type=int, default=60)
parser.add_argument('--repeats', type=int, default=3)
parser.add_argument('--output', default='viewport-checks.json')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
root = Path(__file__).resolve().parents[1]
out = root/'feasibility/ngc2903_imports'
runtime = runpy.run_path(str(root/'tools/ngc2903_runtime.py'))
orders = [('independent','joined','edit_mesh'),('edit_mesh','joined','independent'),('joined','independent','edit_mesh')]
jobs = [(trial+1,method) for trial in range(args.repeats) for method in orders[trial%3]]
report = dict(protocol='Actual Material Preview viewport; one maximised area; changed orientation each frame; wm.redraw_timer DRAW_WIN_SWAP once per frame. Synchronous redraw throughput includes Python and swap overhead, is not natural mouse-orbit FPS; may be limited by display/vsync. No modal timer during fixed-projection measurement.',
              gpu=dict(vendor=gpu.platform.vendor_get(),renderer=gpu.platform.renderer_get(),version=gpu.platform.version_get()),
              blender=bpy.app.version_string,frames_per_direction=args.frames,warmup_frames=8,runs=[])
job = 0
direction_index = 0
record = None
axes = [('XY',2),('XZ',1),('ZY',0)]

def save():
    (out/args.output).write_text(json.dumps(report,indent=2),encoding='utf-8')

def tick():
    global job,direction_index,record
    try:
        if job>=len(jobs):
            report['complete'] = True
            save()
            print('VIEWPORT_BENCHMARK_COMPLETE',flush=True)
            bpy.ops.wm.quit_blender()
            return None
        if record is None:
            trial,method = jobs[job]
            t = time.perf_counter()
            bpy.ops.wm.open_mainfile(filepath=str(out/method/'NGC2903.blend'),use_scripts=True)
            load = time.perf_counter()-t
            window = bpy.context.window_manager.windows[0]
            area = max((a for a in window.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
            with bpy.context.temp_override(window=window,area=area):
                bpy.ops.screen.screen_full_area(use_hide_panels=True)
            record = dict(method=method,repeat=trial,blend_open_seconds=load,_load_started=t,directions=[])
            report['runs'].append(record)
            direction_index = 0
            return .0
        projection,axis = axes[direction_index//2]
        sign = 1 if direction_index%2==0 else -1
        window = bpy.context.window_manager.windows[0]
        scene = window.scene
        # Stop auto-started switching while measuring fixed-projection orbits.
        state=bpy.app.driver_namespace.get('_ngc2903_switcher')
        if state:
            state['active']=False
        direction = Vector((0,0,0))
        direction[axis]=sign*6
        change_started=time.perf_counter()
        runtime['apply_projection'](scene,'NGC2903_'+projection,direction)
        change_seconds=time.perf_counter()-change_started
        area = next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region = next(r for r in area.regions if r.type=='WINDOW')
        space = area.spaces.active
        space.shading.type = 'MATERIAL'
        space.region_3d.view_perspective = 'ORTHO'
        times = []
        first_draw = None
        with bpy.context.temp_override(window=window,area=area,region=region):
            for frame in range(8+args.frames):
                angle = 2*math.pi*frame/args.frames
                direction = Vector((0,0,0))
                direction[axis] = sign*6
                direction[(axis+1)%3] = .7*math.cos(angle)
                direction[(axis+2)%3] = .7*math.sin(angle)
                t = time.perf_counter()
                space.region_3d.view_rotation = (-direction).to_track_quat('-Z','Y')
                area.tag_redraw()
                bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                duration = time.perf_counter()-t
                if frame==0:
                    first_draw = duration
                    if direction_index==0:
                        record['load_to_first_forced_draw_seconds'] = time.perf_counter()-record.pop('_load_started')
                if frame>=8:
                    times.append(duration)
        ordered = sorted(times)
        result = dict(projection=projection,sign=sign,viewport_pixels=[region.width,region.height],
                      visibility_and_order_update_seconds=change_seconds,
                      first_draw_seconds=first_draw,frame_seconds=times,
                      fps=len(times)/sum(times),median_frame_ms=ordered[len(ordered)//2]*1000,
                      p95_frame_ms=ordered[min(len(ordered)-1,math.ceil(len(ordered)*.95)-1)]*1000)
        try:
            result['global_gpu_memory_used_total_mib']=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,memory.total','--format=csv,noheader,nounits'],text=True,timeout=5).strip()
        except Exception as exc:
            result['gpu_memory_read_error']=repr(exc)
        record['directions'].append(result)
        save()
        print('VIEWPORT_DIRECTION',record['method'],record['repeat'],projection,sign,result['fps'],flush=True)
        direction_index += 1
        if direction_index==6:
            job += 1
            record = None
        return .1
    except Exception as exc:
        report['error'] = repr(exc)
        save()
        raise

bpy.app.timers.register(tick,first_interval=1,persistent=True)
