"""Actual before/after switch timings, visible pixels and native shading UI."""
from pathlib import Path
import sys,time,json,statistics,traceback,importlib.util
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/projection-switch'
sys.path.insert(0,str(ROOT)); import viewer
from viewer import geometry,modes,runtime,ui
viewer.register()
spec=importlib.util.spec_from_file_location('viewer.switch_baseline',OUT/'baseline/geometry.py')
old=importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
report={}; phase=0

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
        style=('before','after')[phase-1]
        colls=[c for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset']]
        for c in colls:
            for ob in c.objects: ob.hide_set(False)
        samples=[]
        with bpy.context.temp_override(area=area,region=region):
            for i in range(24):
                axis=('XY','XZ','ZY')[i%3]; negative=(i//3)%2==1
                direction=Vector((0,0,0)); direction[geometry.AXES[axis]]=-1 if negative else 1
                area.spaces.active.region_3d.view_rotation=direction.to_track_quat('Z','Y')
                start=time.perf_counter(); (old if style=='before' else geometry).apply_projection(scene,axis,negative)
                update=(time.perf_counter()-start)*1000
                area.tag_redraw(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                samples.append(dict(axis=axis,negative=negative,update_ms=update,total_ms=(time.perf_counter()-start)*1000))
                if style=='after':
                    visible=[c['projection'] for c in colls if any(o.visible_get() for o in c.objects)]
                    assert visible==[axis],visible
                if i in (18,19,20): bpy.ops.screen.screenshot(filepath=str(OUT/(style+'-'+axis+'.png')))
            if style=='after':
                for native,label,tooltip in ui.SHADING_ITEMS:
                    with bpy.context.temp_override(area=area,region=region):
                        assert bpy.ops.frelled.shading(mode=native)=={'FINISHED'}
                    assert area.spaces.active.shading.type==native
                    assert ui.FRELLED_OT_shading.description(None,type('P',(),{'mode':native})())==tooltip
                area.spaces.active.shading.type='MATERIAL'
                assert dict((i[0],i[1]) for i in ui.SHADING_ITEMS)[area.spaces.active.shading.type]=='Full data'
        report[style]=dict(samples=samples,median_ms=statistics.median(x['total_ms'] for x in samples[6:]),cpu_ms=statistics.median(x['update_ms'] for x in samples[6:]))
        (OUT/'production-switch.json').write_text(json.dumps(report,indent=2))
        phase+=1
        if phase==3:
            bpy.ops.wm.quit_blender(); return None
        return .3
    except Exception:
        (OUT/'production-error.txt').write_text(traceback.format_exc()); bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(check,first_interval=2)
