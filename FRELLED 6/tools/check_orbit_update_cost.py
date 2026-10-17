"""CPU orbit-update sanity check on existing copies. Does not measure GPU FPS."""
from pathlib import Path
import sys,json,time,math,statistics
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/renzogram-legend';OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import runtime,renzograms,region_axes,surveys,geometry,modes,analysis,regions
import numpy as np
viewer.register()
report={}
for name,file in [('M33',ROOT/'work/viewer-checks/voxel-coordinates/M33-voxel.blend'),('NGC2903',ROOT/'work/performance-comparison/viewer-ngc.blend')]:
    bpy.ops.wm.open_mainfile(filepath=str(file),use_scripts=False)
    s=bpy.context.scene;s['frelled_viewer']=True
    assert not renzograms.objects(s)
    if '--axes' in sys.argv:
        s.frelled_analysis.filepath=modes.manifest(s)['source']
        assert analysis.redraw(s)
        nz,ny,nx=modes.manifest(s)['shape'];stretch=s.frelled.spectral_stretch
        regions.create(bpy.context,'WholeCube_001','WHOLE_CUBE',(nx/2,nz*stretch/2,ny/2),np.diag((nx,nz*stretch,ny)))
        region_axes.generate(bpy.context)
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    report[name]={'shape':modes.manifest(s)['shape'],'objects':len(s.objects),'mode':modes.current(s),'projections':{}}
    for projection,axis in [('XY',1),('XZ',2),('ZY',0)]:
        direction=Vector((0,0,0));direction[axis]=-6
        area.spaces.active.region_3d.view_rotation=direction.to_track_quat('Z','Y')
        runtime.tick();bpy.context.view_layer.update()
        times=[];changed=[];mapcost=[]
        for i in range(100):
            direction[(axis+1)%3]=.3*math.cos(i*.05);direction[(axis+2)%3]=.3*math.sin(i*.05)
            area.spaces.active.region_3d.view_rotation=direction.to_track_quat('Z','Y')
            begin=time.perf_counter();runtime.tick();bpy.context.view_layer.update();times.append((time.perf_counter()-begin)*1000)
            changed.append(len(list(bpy.context.evaluated_depsgraph_get().updates)))
            begin=time.perf_counter();region_axes.sync_orphans(s)
            for ob in surveys.objects(s):surveys.visible(s,ob)
            renzograms.update(s);mapcost.append((time.perf_counter()-begin)*1000)
        report[name]['projections'][projection]={'median_ms':statistics.median(times),'p95_ms':sorted(times)[94],
            'map_hooks_median_ms':statistics.median(mapcost),'dependency_updates':sum(changed),
            'actual_projection':s.get('frelled_projection')}
    print('ORBIT_CPU',name,report[name],flush=True)
(OUT/('orbit-cpu-axes.json' if '--axes' in sys.argv else 'orbit-cpu.json')).write_text(json.dumps(report,indent=2))
