"""Bounded completed-viewport-capture timings, without event/swap timing noise."""
import json
import os
from pathlib import Path
import statistics
import time
import traceback

import bpy
from mathutils import Quaternion,Vector

face_on=os.environ.get('FRELLED_LOOKUP_FACEON')=='1'
OUT=Path(bpy.data.filepath).parent/('capture-cost-faceon' if face_on else 'capture-cost');OUT.mkdir(exist_ok=True)
stage=0;ns=None;rows=[]


def view():
    window=bpy.context.window_manager.windows[0]
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    return window,area,region


def tick():
    global stage,ns
    try:
        if stage==0:
            assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
            bpy.context.preferences.use_preferences_save=False
            window=bpy.context.window_manager.windows[0]
            editor=next(a for a in window.screen.areas if a.type=='TEXT_EDITOR')
            with bpy.context.temp_override(window=window,area=editor):bpy.ops.text.run_script()
            ns=bpy.app.driver_namespace['_frelled_m33_lookup_probe']['module']
            stage=1;return 3
        window,area,region=view();p=window.scene.transparency_probe
        if stage%2==1 and stage<=7:
            p.count='300';p.preset='neutral';p.mode=('F','L','F','L')[(stage-1)//2]
            ns['reset_view']()
            if face_on:
                area.spaces.active.region_3d.view_rotation=Vector((1,0,0)).to_track_quat('Z','Y')
                area.spaces.active.region_3d.view_distance=350
            stage+=1;return 3
        if stage<=8:
            scene=window.scene;rv=area.spaces.active.region_3d
            scene.render.resolution_x=region.width;scene.render.resolution_y=region.height
            scene.render.resolution_percentage=100;scene.eevee.taa_samples=scene.eevee.taa_render_samples=1
            initial=rv.view_rotation.copy();times=[]
            with bpy.context.temp_override(window=window,area=area,region=region):
                for i in range(8):
                    rv.view_rotation=Quaternion((0,0,1),.01*i) @ initial
                    started=time.perf_counter()
                    bpy.ops.render.opengl(write_still=False,view_context=True)
                    times.append((time.perf_counter()-started)*1000)
                settings=ns['snapshot'](bpy.context)
            rv.view_rotation=initial
            rows.append(dict(mode=p.mode,dimensions=[region.width,region.height],warmups_ms=times[:2],
                             capture_ms=times[2:],median_ms=statistics.median(times[2:]),settings=settings))
            stage+=1;area.tag_redraw();return .5
        report=dict(passed=True,view_configuration='face-on distance 350' if face_on else 'initial oblique distance 750',rows=rows,protocol='Eight blocking native viewport captures per block, two warm-ups excluded. Same 300-plane view and viewport-sized render, one sample. Includes capture/render overhead, excludes timer scheduling and normal window presentation. Not interactive FPS.')
        (OUT/'capture-cost.json').write_text(json.dumps(report,indent=2)+'\n')
        print('LOOKUP_CAPTURE_COST',[(x['mode'],round(x['median_ms'],2)) for x in rows],flush=True)
        bpy.ops.wm.quit_blender();return None
    except Exception:
        (OUT/'error.txt').write_text(traceback.format_exc())
        print(traceback.format_exc(),flush=True)
        bpy.ops.wm.quit_blender();return None


bpy.app.timers.register(tick,first_interval=2)
