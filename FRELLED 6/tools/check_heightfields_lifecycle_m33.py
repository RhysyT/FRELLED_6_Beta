"""Single-M33 failure recovery, UV and resolution invariance checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import sys,json
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/heightfields')
import viewer
from viewer import modes,volumes,jobs,heightfields as hf,geometry,loading_shortcuts
viewer.register();check_setup_project()
bpy.ops.wm.open_mainfile(filepath=str(check_work('fixtures/single/viewer.blend')),use_scripts=False)
s=bpy.context.scene;p=s.frelled
def finish():
    while jobs.active or modes.active_build:jobs.poll_job();modes.poll()
def ob():
    return next(c.objects[0] for c in s.collection.children if c.get('frelled_owner')==s['frelled_dataset'] and c.get('frelled_mode')=='2D' and c['projection']==s['frelled_projection'])
def points():
    a=np.empty(len(ob().data.vertices)*3,dtype=np.float32);ob().data.vertices.foreach_get('co',a);return a.reshape(-1,3)
modes.request_mode(s,'2D');finish();p.height_enabled=True;p.height_vertices=2000
assert not s.get('frelled_slice_error') and len(ob().data.vertices)<=2000,p.status
assert len(ob().data.materials)==1
assert set(f.material_index for f in ob().data.polygons)=={0}
before=points().copy();mesh=ob().data.as_pointer()
p.data_min=-100;p.data_max=1000;p['live_low']=-20.;p['live_high']=50.;geometry.set_appearance(s);modes.sync_slice(s)
np.testing.assert_array_equal(points(),before);assert ob().data.as_pointer()==mesh
# Expected coarse heights independently sampled from the full-resolution noise units.
m=modes.manifest(s);axis=s['frelled_projection'];full=hf.noise_units(hf.read_slice(m,axis,s.frame_current));h,w=full.shape
width,height=hf.grid_size(w,h,2000)
expected=full[np.ix_(np.minimum((np.linspace(0,1,height)*h).astype(int),h-1),np.minimum((np.linspace(0,1,width)*w).astype(int),w-1))]
np.testing.assert_allclose(points()[:width*height,geometry.AXES[axis]],expected.ravel()*(-1 if axis=='XY' else 1),rtol=1e-6,atol=1e-5)
uv=np.empty(len(ob().data.loops)*2,dtype=np.float32);ob().data.uv_layers['SliceUV'].data.foreach_get('uv',uv)
assert uv.min()==0 and uv.max()==1
# Missing source simulation must hide the stale slice and recover; never rename FITS.
original=hf.read_slice
def fail(*args):raise OSError('Injected missing M33 source')
hf.read_slice=fail;hf._samples.clear();s.frame_set(min(s.frame_current+1,s.frame_end))
assert s.get('frelled_slice_error') and ob().hide_get()
hf.read_slice=original;modes.sync_slice(s);assert not s.get('frelled_slice_error') and not ob().hide_get()
p.height_enabled=False;assert len(ob().data.vertices)==4
defaults=loading_shortcuts.settings(p,defaults=True)
assert not defaults['height_enabled'] and not defaults['height_lock'] and defaults['height_vertices']==1000000
viewer.unregister();viewer.register()
(OUT/'lifecycle.json').write_text(json.dumps(dict(single_fits_limit=True,export_and_display_independence=True,full_slice_noise_at_reduced_resolution=True,uv_extent=True,missing_source_recovery=True,auto_defaults=True,registration=True),indent=2))
print('HEIGHTFIELD LIFECYCLE PASSED',flush=True)
