"""Bounded projection-switch visibility and slot reversal comparison."""
from pathlib import Path
import sys,time,json,statistics,traceback
import bpy
from mathutils import Euler
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/projection-switch'
sys.path.insert(0,str(ROOT)); import viewer
from viewer import geometry,modes,runtime
viewer.register(); phase=0; report=[]

def check():
    global phase
    try:
        for callback in (runtime.setup,runtime.tick):
            if bpy.app.timers.is_registered(callback): bpy.app.timers.unregister(callback)
        scene=bpy.context.scene
        area=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
        region=next(r for r in area.regions if r.type=='WINDOW')
        if phase==0:
            modes.reopen(scene)
            if modes.current(scene)!='3D': modes.request_mode(scene,'3D')
            assert modes.ready(scene,'3D')
            assert all(Path(p).exists() for paths in modes.manifest(scene)['projections'].values() for p in paths)
            scene.frelled.show_fits=True; geometry.set_appearance(scene)
            area.spaces.active.shading.type='MATERIAL'
            phase=1; return 3
        style=('collection','object','collection_no_render','object_no_render')[phase-1]
        colls=[c for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset'] and c.get('frelled_mode','3D')=='3D']
        for c in colls:
            c.hide_viewport=False
            for ob in c.objects: ob.hide_set(False)
        samples=[]
        with bpy.context.temp_override(area=area,region=region):
            for i in range(24):
                axis=('XY','XZ','ZY')[i%3]; negative=(i//3)%2==1
                rotation={'XY':(0,0,0),'XZ':(1.570796,0,0),'ZY':(0,1.570796,0)}[axis]
                area.spaces.active.region_3d.view_rotation=Euler(rotation).to_quaternion()
                start=time.perf_counter(); sort_ms=0
                for c in colls:
                    hidden=c['projection']!=axis
                    if style.startswith('collection'):
                        if c.hide_viewport!=hidden: c.hide_viewport=hidden
                    else:
                        if c.objects[0].hide_get()!=hidden: c.objects[0].hide_set(hidden)
                    if not style.endswith('no_render') and c.hide_render!=hidden: c.hide_render=hidden
                    if not hidden:
                        t=time.perf_counter(); geometry.reverse_slots(c.objects[0].data,negative); sort_ms=(time.perf_counter()-t)*1000
                update=(time.perf_counter()-start)*1000
                area.tag_redraw(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                samples.append(dict(axis=axis,negative=negative,update_ms=update,sort_ms=sort_ms,total_ms=(time.perf_counter()-start)*1000))
        report.append(dict(style=style,samples=samples,median_ms=statistics.median(x['total_ms'] for x in samples[6:]),cpu_ms=statistics.median(x['update_ms'] for x in samples[6:]),sort_ms=statistics.median(x['sort_ms'] for x in samples[6:])))
        (OUT/'visibility-experiment.json').write_text(json.dumps(report,indent=2))
        phase+=1
        if phase==5:
            bpy.ops.wm.quit_blender(); return None
        return .3
    except Exception:
        (OUT/'experiment-error.txt').write_text(traceback.format_exc()); bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(check,first_interval=2)
