from pathlib import Path
import sys,json,math,time,uuid
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/spectral-display'; OUT.mkdir(exist_ok=True,parents=True)
import viewer
from viewer import geometry,modes,spectral,jobs,cache
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/viewer-checks/advanced/M33-advanced.blend'),use_scripts=False)
scene=bpy.context.scene; p=scene.frelled
before={o.name:o.data.as_pointer() for o in scene.objects if o.type=='MESH'}
modes.reopen(scene)
assert p.spectral_stretch==1 and not p.velocity_enabled
assert before=={o.name:o.data.as_pointer() for o in scene.objects if o.type=='MESH'}
assert all(g.get('frelled_appearance_version')==5 for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'])

def finish():
    limit=time.monotonic()+90
    while jobs.active or modes.active_build:
        assert time.monotonic()<limit
        jobs.poll_job(); modes.poll(); time.sleep(.002)
def objects():
    return [(c,c.objects[0]) for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset']]
def resources(): return {k:len(getattr(bpy.data,k)) for k in ('meshes','objects','materials','images','node_groups')}
def check_geometry():
    m=modes.manifest(scene); coords={o.name:[tuple(v.co) for v in o.data.vertices] for c,o in objects()}
    for f in (0.,1.,10.,12.5):
        p.spectral_stretch=f
        for c,o in objects():
            assert tuple(o.scale)==(1.,1.,f)
            assert coords[o.name]==[tuple(v.co) for v in o.data.vertices]
            uv=o.data.uv_layers[spectral.UV_NAME]
            assert o.data.uv_layers.active.name=='SliceUV'
            if c.get('frelled_mode')=='2D':
                i=m['indices'][c['projection']][o['frelled_frame']-1]
                assert abs(o.location[geometry.AXES[c['projection']]]-spectral.position(c['projection'],i,m['shape'],f))<1e-5
                if c['projection']=='XY': assert all(abs(v.uv.x-(i+.5)/m['shape'][0])<1e-6 for v in uv.data)
    p.spectral_stretch=-2.; assert p.spectral_stretch==0
    p.spectral_stretch=2.; p.spectral_stretch=float('inf'); assert math.isfinite(p.spectral_stretch)
    bpy.ops.frelled.stretch_cube(); assert p.spectral_stretch==3.75

modes.request_mode(scene,'3D'); finish(); check_geometry()
p.velocity_enabled=True; p.velocity_scheme='viridis'; three=modes.snapshot(scene)
modes.request_mode(scene,'2D'); finish(); assert not p.velocity_enabled and p.velocity_scheme=='jet'
p.velocity_enabled=True; p.velocity_scheme='hot'
for axis in modes.manifest(scene)['projections']:
    modes.project(scene,axis)
    for frame in (1,2,len(modes.manifest(scene)['indices'][axis])):
        scene.frame_set(frame); assert not scene.get('frelled_slice_error'); check_geometry()
two=modes.snapshot(scene); counts=resources()
for i in range(27):
    p.velocity_scheme=viewer.palettes.ITEMS[i][0]; p.velocity_enabled=bool(i%2); p.spectral_stretch=i/2
    geometry.set_appearance(scene)
assert resources()==counts
modes.restore(scene,two); geometry.set_appearance(scene)
modes.request_mode(scene,'3D'); finish(); assert modes.snapshot(scene)==three
modes.request_mode(scene,'2D'); finish(); assert modes.snapshot(scene)==two
p.spectral_stretch=12.5
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-spectral.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-spectral.blend'),use_scripts=False)
scene=bpy.context.scene;p=scene.frelled;modes.reopen(scene)
assert p.spectral_stretch==12.5 and modes.snapshot(scene)==two
for g in bpy.data.node_groups:
    if g.get('frelled_owner')==scene['frelled_dataset']:
        assert g.nodes['Velocity palette'].image.packed_file
        assert g.nodes['Display parameters 0'].image.packed_file
# Import lifecycle: existing matching cache, no worker.
p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits');p.data_min=.001;p.data_max=1.;p.log_scale=True;p.sparse_factor=2
jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/blender.json').read_text())['cache_root'])
for axis in ('xy','xz','zy'): setattr(p,'export_'+axis,False);setattr(p,'import_'+axis,axis=='xy')
old=scene['frelled_dataset'];counts=resources();old_appearance=modes.snapshot(scene)
jobs.start_job(scene,'export');assert jobs.active['process'] is None;jobs.poll_job();jobs.cancel_job()
assert scene['frelled_dataset']==old and p.spectral_stretch==12.5 and resources()==counts
# Fail final activation after reset, exercising explicit stretch rollback.
original=modes.loaded
def fail(s): original(s);raise RuntimeError('injected activation failure')
modes.loaded=fail
jobs.start_job(scene,'export');finish();modes.loaded=original
assert scene['frelled_dataset']==old and p.spectral_stretch==12.5 and resources()==counts
assert modes.snapshot(scene)==old_appearance
jobs.start_job(scene,'export');finish();assert scene['frelled_dataset']!=old and p.spectral_stretch==1
assert set(modes.manifest(scene)['projections'])=={'XY'}
p.spectral_stretch=4.;modes.request_mode(scene,'3D');finish()
assert len(objects())==2 and all(o.scale.z==4 for c,o in objects())
# A real tiny export-only worker must preserve stretch and viewer resources.
p.filepath=str(ROOT/'work/viewer-checks/advanced/tiny.fits');p.data_min=-.1;p.data_max=1.;p.sparse_factor=1
jobs.CACHE_ROOT=OUT/('export-cache-'+uuid.uuid4().hex[:8]);p.export_xy=True;p.import_xy=False
old=scene['frelled_dataset'];counts=resources();snapshot=modes.snapshot(scene)
jobs.start_job(scene,'export');finish()
assert p.status=='Export complete' and scene['frelled_dataset']==old and p.spectral_stretch==4
assert resources()==counts and modes.snapshot(scene)==snapshot
# Pure helper edge cases, plus a real single-channel mesh using valid tiny PNGs.
m=dict(modes.manifest(scene));m['shape']=[1,2,3];m['indices']={'XY':[0]};m['projections']={'XY':[m['projections']['XY'][0]]}
for mode in ('2D','3D'):
    token=uuid.uuid4().hex
    list(geometry.build_cube(scene,m,token,mode))
    c=next(c for c in scene.collection.children if c.get('frelled_owner')==token);o=c.objects[0]
    for factor in (0,1,12.5):
        spectral.transform(o,'XY',mode,m,factor)
        assert o.location.z==0 and all(abs(v.uv.x-.5)<1e-6 for v in o.data.uv_layers[spectral.UV_NAME].data)
    geometry.dispose_dataset(token)
(OUT/'geometry-lifecycle.json').write_text(json.dumps(dict(migration_in_place=True,both_modes=True,stretch_factors=[0,1,3.75,10,12.5],all_palettes_stable_resources=True,sparse_playback=True,save_reopen=True,cancel_cleanup=True,activation_rollback=True,replacement_reset=True,lazy_mode_inherits=True,export_only_preserves=True,single_channel=True),indent=2))
print('SPECTRAL_GEOMETRY_LIFECYCLE_PASSED',flush=True)
