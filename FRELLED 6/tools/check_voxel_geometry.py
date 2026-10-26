"""Voxel-coordinate migration, origin anchoring and sparse playback checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import sys,json
import bpy,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=check_work('viewer-checks/voxel-coordinates');sys.path.insert(0,str(ROOT))
bpy.ops.wm.open_mainfile(filepath=str(check_work('fixtures/single/viewer.blend')),use_scripts=False)
import viewer
from viewer import geometry,modes,spectral
viewer.register();check_setup_project();scene=bpy.context.scene;p=scene.frelled;token=scene['frelled_dataset']
owned=lambda:[(c,c.objects[0]) for c in scene.collection.children if c.get('frelled_owner')==token]
resources=lambda:{k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','images','node_groups')}
counts=resources();saved_appearance=modes.snapshot(scene);saved_stretch=p.spectral_stretch
uv_before={o.name:[tuple(v.uv) for v in o.data.uv_layers['FrelledSpectral'].data] for c,o in owned()}
meshes={o.name:o.data.as_pointer() for c,o in owned()}
modes.reopen(scene);assert resources()==counts and modes.snapshot(scene)==saved_appearance and p.spectral_stretch==saved_stretch
m=modes.manifest(scene)
for c,o in owned():
    assert o.data.as_pointer()==meshes[o.name]
    assert np.max(abs(np.array(uv_before[o.name])-np.array([tuple(v.uv) for v in o.data.uv_layers['FrelledSpectral'].data])))<1e-6
    indices=m['indices'][c['projection']] if c.get('frelled_mode','3D')=='3D' else [0]
    expected=[v for i in indices for v in geometry.vertices(c['projection'],i,m['shape'])]
    assert np.array_equal(np.array(expected),np.array([tuple(v.co) for v in o.data.vertices]))
verts={o.name:[tuple(v.co) for v in o.data.vertices] for c,o in owned()}
for factor in (0.,1.,3.75,12.5):
    p.spectral_stretch=factor
    for c,o in owned():
        assert verts[o.name]==[tuple(v.co) for v in o.data.vertices]
        assert tuple(o.scale)==(1.,factor,1.)
    for mode in ('2D','3D'):
        modes.request_mode(scene,mode)
        while modes.active_build:modes.poll()
        for axis in m['projections']:
            modes.project(scene,axis)
            if mode=='2D':
                for frame in (1,len(m['indices'][axis])):
                    scene.frame_set(frame);o=next(o for c,o in owned() if c.get('frelled_mode')=='2D' and c['projection']==axis)
                    assert o.location[geometry.AXES[axis]]==m['indices'][axis][frame-1]*(factor if axis=='XY' else 1)
                    if axis=='XY' and frame==1:assert o.location.y==0
before={o.name:[tuple(v.co) for v in o.data.vertices] for c,o in owned()};modes.reopen(scene)
assert before=={o.name:[tuple(v.co) for v in o.data.vertices] for c,o in owned()}
check_save(filepath=str(OUT/'M33-voxel.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-voxel.blend'),use_scripts=False);scene=bpy.context.scene;p=scene.frelled
assert before=={o.name:[tuple(v.co) for v in o.data.vertices] for c,o in owned()}
assert all(o.data.get('frelled_coordinates')==3 for c,o in owned())
# A new, one-projection viewer must share the migrated coordinate convention.
new='new-coordinate-check';subset=dict(m,projections={'XY':m['projections']['XY']},indices={'XY':m['indices']['XY']})
for mode in ('3D','2D'):
    list(geometry.build_cube(scene,subset,new,mode))
    c=next(c for c in scene.collection.children if c.get('frelled_owner')==new and c.get('frelled_mode')==mode)
    assert c.objects[0].data.get('frelled_coordinates')==3
geometry.dispose_dataset(new)
(OUT/'geometry.json').write_text(json.dumps(dict(migration_in_place=True,scalar_and_velocity_uvs_preserved=True,unit_voxels=True,zero_channel_anchored=True,both_modes_sparse_playback=True,idempotent_save_reopen=True,new_construction=True,appearance_preserved=True),indent=2))
print('VOXEL_GEOMETRY_PASSED',flush=True)
