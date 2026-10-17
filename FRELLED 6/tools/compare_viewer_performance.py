"""Matched actual-GUI redraw measurements, preserving all input blends."""
from pathlib import Path
import argparse
import json
import math
import sys
import time
import subprocess
import bpy
import gpu
from mathutils import Vector
DEV=Path(__file__).resolve().parents[1]
PROJECT=DEV.parent
OUT=DEV/'work/performance-comparison'
sys.path.insert(0,str(DEV))
import viewer
viewer.register()
for callback in (viewer.runtime.setup,viewer.runtime.tick):
    if bpy.app.timers.is_registered(callback):bpy.app.timers.unregister(callback)
for seq,cb in [(bpy.app.handlers.load_pre,viewer.runtime.before_load),(bpy.app.handlers.load_post,viewer.runtime.after_load)]:
    if cb in seq:seq.remove(cb)
old={}
exec((PROJECT/'tools/ngc2903_runtime.py').read_text().rsplit('\nregister()',1)[0],old)
parser=argparse.ArgumentParser()
parser.add_argument('--output',default='comparison.json')
parser.add_argument('--frames',type=int,default=60)
parser.add_argument('--opacity',type=float,default=.1)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
report=dict(protocol='Matched fullscreen Material Preview, opacity recorded separately, clip 0, white, Standard, nearest 16-bit, same 19.285 view distance and 32 samples. One DRAW_WIN_SWAP per changed orbit frame. Two alternating-order trials. Includes synchronous whole-window swap/Python overhead; not natural mouse event FPS. Cold first draws and warmed switches separate. Polling mode calls the original/current runtime update every >=150ms; quiet mode isolates drawing.',
    blender=bpy.app.version_string,gpu=gpu.platform.renderer_get(),power='User confirms mains',opacity=args.opacity,runs=[])
queue=[('prototype',1),('viewer',1),('viewer',2),('prototype',2)]
job=0
step=-1
record=None

def save():
    (OUT/args.output).write_text(json.dumps(report,indent=2))

def stats(times):
    ordered=sorted(times)
    return dict(fps=len(times)/sum(times),median_ms=ordered[len(ordered)//2]*1000,
                p95_ms=ordered[math.ceil(len(ordered)*.95)-1]*1000,max_ms=max(times)*1000)

def apply(scene,case,direction):
    if case=='viewer':
        p=viewer.geometry.choose_projection(direction,scene.get('frelled_projection'))
        viewer.geometry.apply_projection(scene,p,direction[viewer.geometry.AXES[p]]<0)
    else:
        p=old['choose_projection'](direction,scene.get('ngc2903_projection'))
        old['apply_projection'](scene,p,direction)

def tick():
    global job,step,record
    try:
        if job==len(queue):
            report['complete']=True;save();print('COMPARISON_COMPLETE',flush=True)
            bpy.ops.wm.quit_blender();return None
        case,trial=queue[job]
        if step==-1:
            path=(OUT/'viewer-ngc.blend' if case=='viewer' else PROJECT/'feasibility/ngc2903_imports/edit_mesh/NGC2903.blend')
            bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
            window=bpy.context.window_manager.windows[0]
            area=max((a for a in window.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
            with bpy.context.temp_override(window=window,area=area):
                bpy.ops.screen.screen_full_area(use_hide_panels=True)
            scene=window.scene
            scene.eevee.taa_samples=32
            scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
            if case=='viewer':
                scene.frelled.opacity=args.opacity
                viewer.geometry.set_appearance(scene)
            if case=='prototype':
                for mat in bpy.data.materials:
                    if not mat.use_nodes:continue
                    mix=next(n for n in mat.node_tree.nodes if n.type=='MIX_SHADER')
                    link=mix.inputs[0].links[0]
                    source=link.from_socket
                    mat.node_tree.links.remove(link)
                    mult=mat.node_tree.nodes.new('ShaderNodeMath');mult.operation='MULTIPLY';mult.inputs[1].default_value=args.opacity
                    mat.node_tree.links.new(source,mult.inputs[0]);mat.node_tree.links.new(mult.outputs[0],mix.inputs[0])
            record=dict(case=case,trial=trial,directions=[],switches=[])
            report['runs'].append(record)
            step=0
            return 1
        window=bpy.context.window_manager.windows[0];scene=window.scene
        area=max((a for a in window.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
        region=next(r for r in area.regions if r.type=='WINDOW')
        space=area.spaces.active
        space.show_region_ui=False;space.show_region_toolbar=False
        space.shading.type='MATERIAL'
        space.shading.use_scene_world=space.shading.use_scene_lights=True
        space.shading.use_scene_world_render=space.shading.use_scene_lights_render=True
        space.overlay.show_overlays=True;space.overlay.show_outline_selected=True
        space.overlay.show_floor=space.overlay.show_axis_x=space.overlay.show_axis_y=False
        space.overlay.show_extras=space.overlay.show_cursor=space.overlay.show_text=False
        space.show_gizmo=False;space.clip_start=.001;space.clip_end=10000
        space.region_3d.view_perspective='ORTHO';space.region_3d.view_location=(0,0,0);space.region_3d.view_distance=19.285
        with bpy.context.temp_override(window=window,area=area,region=region):
            if step<12:
                mode='quiet' if step<6 else 'polling'
                k=step%6;axis=(2,1,0)[k//2];sign=1 if k%2==0 else -1
                direction=Vector((0,0,0));direction[axis]=sign*6
                apply(scene,case,direction)
                times=[];pollframes=[];pollcosts=[];lastpoll=0
                for frame in range(10+args.frames):
                    angle=2*math.pi*frame/args.frames
                    direction=Vector((0,0,0));direction[axis]=sign*6
                    direction[(axis+1)%3]=.7*math.cos(angle);direction[(axis+2)%3]=.7*math.sin(angle)
                    t=time.perf_counter();polled=False
                    space.region_3d.view_rotation=direction.to_track_quat('Z','Y')
                    if mode=='polling' and t-lastpoll>=.15:
                        t0=time.perf_counter()
                        if case=='viewer':viewer.runtime.tick()
                        else:apply(scene,case,direction)
                        cost=time.perf_counter()-t0;lastpoll=t;polled=True
                        if frame>=10:pollcosts.append(cost)
                    area.tag_redraw();bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                    elapsed=time.perf_counter()-t
                    if frame==0:first=elapsed
                    if frame>=10:times.append(elapsed);pollframes.append(polled)
                result=dict(projection=('XY','XZ','ZY')[k//2],sign=sign,mode=mode,pixels=[region.width,region.height],
                            first_draw_ms=first*1000,seconds=times,polled=pollframes,poll_seconds=pollcosts,**stats(times))
                record['directions'].append(result)
                print('RESULT',case,trial,mode,result['projection'],sign,round(result['fps'],1),round(result['p95_ms'],1),flush=True)
            else:
                for axis in (2,1,0):
                    for i in range(8):
                        direction=Vector((0,0,0));direction[axis]=6 if i%2==0 else -6
                        t=time.perf_counter();apply(scene,case,direction);u=time.perf_counter()
                        space.region_3d.view_rotation=direction.to_track_quat('Z','Y')
                        area.tag_redraw();bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                        if i>=2:record['switches'].append(dict(axis=axis,update_ms=(u-t)*1000,total_ms=(time.perf_counter()-t)*1000))
                try:record['gpu_memory_mib']=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],text=True).strip()
                except Exception:pass
                job+=1;step=-2
        step+=1;save();return .1
    except Exception as exc:
        report['error']=repr(exc);save();print('BENCHMARK_ERROR',repr(exc),flush=True)
        bpy.ops.wm.quit_blender();raise

bpy.app.timers.register(tick,first_interval=1,persistent=True)
