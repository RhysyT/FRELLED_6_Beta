"""Bounded comparison of live slider updates, not an orbit FPS benchmark."""
from pathlib import Path
import importlib.util
import json
import statistics
import sys
import time
import traceback
import bpy
from mathutils import Quaternion
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/display-refinements'
which=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'current'
code=OUT/'baseline' if which=='baseline' else ROOT/'viewer'
spec=importlib.util.spec_from_file_location('viewer',code/'__init__.py',submodule_search_locations=[str(code)])
viewer=importlib.util.module_from_spec(spec); sys.modules['viewer']=viewer; spec.loader.exec_module(viewer)
viewer.register()
from viewer import geometry,runtime,modes
report={'implementation':which,'runs':[]}; phase=0

def check():
    global phase
    try:
        scene=bpy.context.scene
        for callback in (runtime.setup,runtime.tick):
            if bpy.app.timers.is_registered(callback): bpy.app.timers.unregister(callback)
        area=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
        region=next(r for r in area.regions if r.type=='WINDOW')
        if phase==0:
            modes.reopen(scene)
            if modes.current(scene) != '3D': modes.request_mode(scene, '3D')
            assert modes.ready(scene, '3D')
            assert all(Path(path).is_file() for paths in modes.manifest(scene)['projections'].values() for path in paths), 'Missing input PNGs'
            scene.frelled.scheme='GREY'; scene.frelled.independent_colours=False
            scene.frelled.brightness=0.; scene.frelled.contrast=1.
            area.spaces.active.shading.type='MATERIAL'
            area.spaces.active.region_3d.view_rotation=Quaternion((1,0,0,0))
            geometry.apply_projection(scene,'XY',False)
            geometry.set_appearance(scene)
            report['scalar_images']=len([i for i in bpy.data.images if i.get('frelled_owner')==scene['frelled_dataset'] and not i.get('frelled_palette') and not i.get('frelled_controls')])
            report['pixels']=[region.width,region.height]
            phase=1; return 4
        name=('unchanged','slider_no_orbit_check','slider_with_orbit_check')[phase-1]
        times=[]; updates=[]
        with bpy.context.temp_override(area=area,region=region):
            for i in range(14):
                if name!='unchanged': scene.frelled['live_high']=.35 + (i%7)*.05
                t=time.perf_counter(); geometry.set_appearance(scene); u=time.perf_counter()
                if name=='slider_with_orbit_check': runtime.tick()
                area.tag_redraw(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                if i>=2:
                    times.append((time.perf_counter()-t)*1000); updates.append((u-t)*1000)
        report['runs'].append(dict(case=name,median_ms=statistics.median(times),max_ms=max(times),update_median_ms=statistics.median(updates),samples_ms=times))
        (OUT/(which+'-slider.json')).write_text(json.dumps(report,indent=2))
        print('SLIDER_CHECK',which,name,round(statistics.median(times),2),flush=True)
        phase+=1
        if phase==4:
            bpy.ops.wm.quit_blender(); return None
        return .2
    except Exception:
        report['error']=traceback.format_exc(); (OUT/(which+'-slider.json')).write_text(json.dumps(report,indent=2))
        print(report['error'],flush=True); bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(check,first_interval=2)
