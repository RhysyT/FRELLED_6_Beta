"""Check real GUI auto-start, then time warmed direction switches (not steady FPS)."""
import bpy
import json
import time
from pathlib import Path
from mathutils import Vector
dest=Path(bpy.data.filepath).parent
phase=0
checks=[]
directions=[(0,0,6),(0,0,-6),(0,6,0),(0,-6,0),(6,0,0),(-6,0,0)]
report={'protocol':'Actual Material Preview window, embedded startup checked in six directions; then repeated warmed sign changes with DRAW_WIN_SWAP. Includes window redraw and swap overhead. Not steady FPS or mouse-input latency; modal poll is excluded from timed calls.'}

def tick():
    global phase
    try:
        window=bpy.context.window_manager.windows[0]
        scene=window.scene
        area=max((a for a in window.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
        static=scene['switch_mode']=='six_static'
        if phase>0:
            p=('XY','XZ','ZY')[(phase-1)//2]
            reverse=(phase-1)%2==1
            target='Cube_'+p+('_Neg' if static and reverse else '_Pos')
            visible=[c.name for c in scene.collection.children if c.name.startswith('Cube_') and not c.hide_viewport]
            order=[bool(o.data.get('reverse_order',False)) for o in bpy.data.collections[target].objects]
            checks.append(dict(projection=p,negative=reverse,visible=visible,passed=visible==[target] and all(x==reverse for x in order)))
        if phase<6:
            area.spaces.active.region_3d.view_rotation=(-Vector(directions[phase])).to_track_quat('-Z','Y')
            phase+=1
            return 2.0
        state=bpy.app.driver_namespace.get('_master_cube_switcher',{})
        report.update(dataset=scene['dataset'],mode=scene['switch_mode'],autoexec_failed=bpy.app.autoexec_fail,
                      auto_start_active=state.get('active',False),checks=checks,
                      overlays=area.spaces.active.overlay.show_overlays,
                      selected_outlines=area.spaces.active.overlay.show_outline_selected)
        report['startup_passed']=not report['autoexec_failed'] and report['auto_start_active'] and report['overlays'] and report['selected_outlines'] and all(c['passed'] for c in checks)
        state['active']=False
        # Execute helpers without registering a second startup timer.
        namespace={}
        source=bpy.data.texts['master_cube_runtime.py'].as_string()
        exec(source.rsplit('\nregister()',1)[0],namespace)
        region=next(r for r in area.regions if r.type=='WINDOW')
        report['viewport_pixels']=[region.width,region.height]
        report['switches']=[]
        with bpy.context.temp_override(window=window,area=area,region=region):
            for p,axis in (('XY',2),('XZ',1),('ZY',0)):
                for step in range(8):
                    negative=bool(step%2)
                    d=Vector((0,0,0)); d[axis]=-6 if negative else 6
                    started=time.perf_counter()
                    namespace['apply'](scene,p,negative)
                    updated=time.perf_counter()
                    area.spaces.active.region_3d.view_rotation=(-d).to_track_quat('-Z','Y')
                    area.tag_redraw()
                    bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                    ended=time.perf_counter()
                    if step>=2:
                        report['switches'].append(dict(projection=p,negative=negative,
                          update_ms=(updated-started)*1000,first_draw_ms=(ended-updated)*1000,total_ms=(ended-started)*1000))
        report['complete']=True
        (dest/'viewport-check.json').write_text(json.dumps(report,indent=2))
        print('VIEWPORT_CHECK_COMPLETE',json.dumps(report),flush=True)
        bpy.ops.wm.quit_blender()
        return None
    except Exception as exc:
        report['error']=repr(exc)
        (dest/'viewport-check.json').write_text(json.dumps(report,indent=2))
        bpy.ops.wm.quit_blender()
        raise

bpy.app.timers.register(tick,first_interval=3.0)
