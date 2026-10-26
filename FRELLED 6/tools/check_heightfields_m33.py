"""M33-only heightfield lifecycle, numerical checks and bounded mesh benchmark."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import sys, json, time
import bpy
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
OUT = check_work('viewer-checks/heightfields'); OUT.mkdir(parents=True, exist_ok=True)
import viewer
from viewer import modes, heightfields as hf, spectral, volumes, jobs
viewer.register();check_setup_project()
bpy.ops.wm.open_mainfile(filepath=str(check_work('fixtures/single/viewer.blend')), use_scripts=False)
s = bpy.context.scene; p = s.frelled
modes.reopen(s)
def finish():
    while jobs.active or modes.active_build: jobs.poll_job(); modes.poll()
def ob(axis=None):
    return next(c.objects[0] for c in s.collection.children if c.get('frelled_owner') == s['frelled_dataset'] and c.get('frelled_mode') == '2D' and c.get('projection') == (axis or s['frelled_projection']))
def points():
    a = np.empty(len(ob().data.vertices)*3, dtype=np.float32); ob().data.vertices.foreach_get('co', a); return a.reshape(-1,3)
checks = {}
modes.request_mode(s, '2D'); finish()
p.height_enabled = True
assert not s.get('frelled_slice_error'), p.status
manifest = modes.manifest(s)
for axis in manifest['projections']:
    modes.project(s, axis)
    for frame in (1, max(1, len(manifest['projections'][axis])//2)):
        s.frame_set(frame)
        data = hf.read_slice(manifest, axis, frame)
        assert len(ob().data.vertices) == max(2,data.shape[0])*max(2,data.shape[1])
        for function in ('LINEAR', 'LOG', 'SQRT'):
            p.height_function = function
            expected = hf.heights(data, function, p.height_scale).ravel() * (-1 if axis == 'XY' else 1)
            np.testing.assert_allclose(points()[:, spectral.AXES[axis]], expected, rtol=1e-6, atol=1e-5)
        index = manifest['indices'][axis][frame-1]
        assert abs(ob().location[spectral.AXES[axis]]-spectral.position(axis,index,manifest['shape'],p.spectral_stretch)) < 1e-5
        assert all(len(ob(a).data.vertices)==4 for a in manifest['projections'] if a != axis)
checks['all_axes_frames_functions_baselines_hidden_planes'] = True
pointer = ob().data.as_pointer(); before = points().copy()
p.height_scale = 2
assert ob().data.as_pointer() == pointer
np.testing.assert_allclose(points()[:,spectral.AXES[s['frelled_projection']]],before[:,spectral.AXES[s['frelled_projection']]]*2)
p.height_lock = True; axis = s['frelled_projection']; modes.project(s, next(a for a in manifest['projections'] if a != axis)); assert s['frelled_projection'] == axis
p.height_lock = False
p.height_vertices = 1000
assert len(ob().data.vertices) <= 1000
p.height_limit = False
assert len(ob().data.vertices) == hf.read_slice(manifest,axis,s.frame_current).size
p.height_enabled = False
assert all(len(ob(a).data.vertices)==4 for a in manifest['projections'])
checks['scale_reuses_mesh_lock_limit_disable'] = True
p.height_enabled=True; p.height_lock=True
check_save(filepath=str(OUT/'M33-heightfield.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-heightfield.blend'),use_scripts=False)
s=bpy.context.scene;p=s.frelled;modes.reopen(s)
assert p.height_enabled and p.height_lock and ob().data.get('frelled_heightfield') and not s.get('frelled_slice_error')
modes.request_mode(s,'3D');finish()
assert modes.current(s)=='3D'
modes.request_mode(s,'2D');finish();assert not s.get('frelled_slice_error')
checks['save_reopen_modes']=True
# Independent transform properties, including zero/negative/nonfinite input.
v=np.array([[-4.,-1.,0.,1.,4.,np.nan]])
for f in ('LINEAR','LOG','SQRT'):
    a=hf.heights(v,f,1);assert np.isfinite(a).all() and a[0,2]==0 and a[0,5]==0
    np.testing.assert_allclose(a[0,:2],-a[0,4:2:-1])
assert hf.heights(np.full((2,2),np.nan),'LOG',1).sum()==0
assert np.isfinite(hf.heights(np.ones((2,2)),'LINEAR',1)).all()
checks['signed_constant_missing_values']=True
# Benchmark only M33-derived samples: enlarge this slice, not an image cube.
data=hf.read_slice(manifest,'XY',max(1,len(manifest['projections']['XY'])//2))
timings=[]  # Functional runs need no retained benchmark evidence.
for width,height in (() if '--no-benchmark' in sys.argv else ((300,270),(1054,948),(1490,1341),(2108,1896))):
    t=time.perf_counter()
    values=data[np.ix_(np.minimum(np.arange(height)*data.shape[0]//height,data.shape[0]-1),np.minimum(np.arange(width)*data.shape[1]//width,data.shape[1]-1))]
    displacement=hf.heights(values,'LINEAR',1)
    mesh=hf.mesh_grid('XY',(80,height,width),width,height,1,'heightfield-benchmark')
    a=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',a);a.reshape(-1,3)[:,1]=-displacement.ravel();mesh.vertices.foreach_set('co',a)
    mesh['frelled_heightfield']='benchmark'
    obj=bpy.data.objects.new('heightfield benchmark',mesh);s.collection.objects.link(obj)
    spectral.coordinates(obj,'XY','2D',dict(shape=(80,height,width),indices={'XY':list(range(80))}),force=True)
    mesh.update();bpy.context.view_layer.update()
    build=time.perf_counter()-t
    t=time.perf_counter();displacement=hf.heights(values,'LOG',1);a.reshape(-1,3)[:,1]=-displacement.ravel();mesh.vertices.foreach_set('co',a);mesh.update();bpy.context.view_layer.update();update=time.perf_counter()-t
    timings.append(dict(vertices=width*height,build_seconds=build,update_seconds=update));print(timings[-1],flush=True)
    bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
    if build>5:break
(OUT/'checks.json').write_text(json.dumps(dict(checks=checks,benchmarks=timings),indent=2))
print('HEIGHTFIELDS PASSED',flush=True)
