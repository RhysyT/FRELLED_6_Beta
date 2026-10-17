"""M33-only 2D/3D construction, sharing, timeline, rollback and persistence."""
from pathlib import Path
import json
import sys
import time
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/viewer-checks/two-d'
sys.path.insert(0, str(ROOT))
import viewer
from viewer import geometry, modes, jobs
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene['frelled_code_root'] = str(ROOT)
scene.frame_start=5; scene.frame_end=65; scene.frame_set(23)
scene.frame_preview_start=9; scene.frame_preview_end=22; scene.use_preview_range=True
timeline={k:getattr(scene,k) for k in modes.TIMELINE_FIELDS}
old_lock=scene.render.use_lock_interface
source=ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits'
scene.frelled.filepath=str(source)
scene.frelled.data_min=.001; scene.frelled.data_max=1.; scene.frelled.log_scale=True


def finish():
    deadline=time.monotonic()+60
    while jobs.active or modes.active_build:
        assert time.monotonic()<deadline
        jobs.poll_job(); modes.poll()
    assert not any(s in scene.frelled.status for s in ('Error:', 'Unable')),scene.frelled.status


def blocks(kind):
    return [b for b in getattr(bpy.data,kind) if b.get('frelled_owner')==scene['frelled_dataset']]


def scalar_images():
    return [im for im in blocks('images') if not im.get('frelled_palette')]


def plane(projection):
    return next(c.objects[0] for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset']
                and c.get('frelled_mode')=='2D' and c.get('projection')==projection)


def verify_slice(projection, frame):
    n=len(modes.manifest(scene)['projections'][projection])
    ob=plane(projection)
    assert scene.frame_current==frame and scene.frame_start==1 and scene.frame_end==n
    assert ob['frelled_frame']==frame,(projection,frame,ob['frelled_frame'])
    assert abs(ob.location[geometry.AXES[projection]]-.01*(frame-1-(n-1)/2))<1e-6
    tex=next(node for node in ob.data.materials[0].node_tree.nodes if node.type=='TEX_IMAGE')
    assert Path(tex.image.filepath).name==f'{projection}_{frame-1:05d}.png'
    visible=[c for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset'] and not c.hide_viewport]
    assert len(visible)==1 and visible[0]['frelled_mode']=='2D' and visible[0]['projection']==projection


modes.request_mode(scene,'2D')
jobs.start_job(scene,'export'); finish()
assert modes.ready(scene,'2D') and not modes.ready(scene,'3D')
assert len(blocks('objects'))==3 and all(len(o.data.polygons)==1 for o in blocks('objects'))
assert len(scalar_images())==3
verify_slice('XY',40)
assert scene.render.use_lock_interface and not scene.use_preview_range
manifest=json.loads(scene['frelled_manifest'])
timestamps={p:Path(p).stat().st_mtime_ns for paths in manifest['projections'].values() for p in paths}
for projection in ('XY','XZ','ZY'):
    modes.project(scene,projection)
    n=len(manifest['projections'][projection])
    for frame in (1,(n+1)//2,n):
        scene.frame_set(frame); verify_slice(projection,frame)
    scene.frame_set(-4); verify_slice(projection,1)
    scene.frame_set(n+12); verify_slice(projection,n)
    scene.frame_set(7)
modes.project(scene,'XY'); verify_slice('XY',7)
modes.project(scene,'XY',True); verify_slice('XY',7)
visited_paths={str(Path(bpy.path.abspath(im.filepath)).resolve()) for im in scalar_images()}
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-2D-only.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-2D-only.blend'),use_scripts=False)
scene=bpy.context.scene
reopened_paths={str(Path(bpy.path.abspath(im.filepath)).resolve()) for im in scalar_images()}
assert not modes.ready(scene,'3D'), 'Unexpected 3D collections after 2D-only save'
assert visited_paths==reopened_paths, (visited_paths-reopened_paths,reopened_paths-visited_paths)
verify_slice('XY',7)
scene.frelled.scheme='viridis'; scene.frelled.brightness=.15
scene.frelled['live_low']=.01; scene.frelled['live_high']=.2
geometry.set_appearance(scene)
two_d_snapshot=modes.snapshot(scene)
group2=next(g for g in blocks('node_groups') if g.get('frelled_mode')=='2D')
range2=tuple(group2.nodes['Live range'].inputs[k].default_value for k in ('From Min','From Max'))
before_counts={k:len(blocks(k)) for k in ('objects','meshes','materials','images','node_groups','collections')}
modes.request_mode(scene,'3D'); modes.poll(); modes.cancel()
assert modes.current(scene)=='2D' and not modes.ready(scene,'3D')
assert before_counts=={k:len(blocks(k)) for k in before_counts}
verify_slice('XY',7)
# Force an image-load failure in a lazy build, leaving the existing files intact.
modes.request_mode(scene,'3D'); modes.poll()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-save-during-preparation.blend'))
assert modes.active_build is None and modes.current(scene)=='2D' and not modes.ready(scene,'3D')
assert before_counts=={k:len(blocks(k)) for k in before_counts}
bad=json.loads(json.dumps(manifest)); bad['projections']['XY'][20]=str(OUT/'missing.png')
modes._manifests[scene['frelled_dataset']]=bad
modes.request_mode(scene,'3D')
while modes.active_build: modes.poll()
assert 'Unable to prepare' in scene.frelled.status
assert modes.current(scene)=='2D' and not modes.ready(scene,'3D')
assert before_counts=={k:len(blocks(k)) for k in before_counts}
modes._manifests[scene['frelled_dataset']]=manifest
modes.request_mode(scene,'3D'); finish()
assert modes.ready(scene,'3D') and modes.snapshot(scene)==two_d_snapshot
assert {k:getattr(scene,k) for k in modes.TIMELINE_FIELDS}==timeline
assert scene.render.use_lock_interface==old_lock
assert len(blocks('objects'))==6 and len(scalar_images())==650
paths=[str(Path(im.filepath).resolve()) for im in scalar_images()]
assert len(set(paths))==650
scene.frelled.scheme='hot'; scene.frelled.brightness=-.1
scene.frelled['live_low']=.02; scene.frelled['live_high']=.5
geometry.set_appearance(scene)
three_d_snapshot=modes.snapshot(scene)
assert tuple(group2.nodes['Live range'].inputs[k].default_value for k in ('From Min','From Max'))==range2
for _ in range(3):
    modes.request_mode(scene,'2D'); assert modes.snapshot(scene)==two_d_snapshot; verify_slice('XY',7)
    modes.request_mode(scene,'3D'); assert modes.snapshot(scene)==three_d_snapshot
assert len(scalar_images())==650 and len(blocks('objects'))==6
assert timestamps=={p:Path(p).stat().st_mtime_ns for p in timestamps}
modes.request_mode(scene,'2D')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-both-modes.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-both-modes.blend'),use_scripts=False)
scene=bpy.context.scene
assert modes.current(scene)=='2D' and modes.snapshot(scene)==two_d_snapshot
verify_slice('XY',7)
modes.request_mode(scene,'3D'); assert modes.snapshot(scene)==three_d_snapshot
modes.request_mode(scene,'2D')
# Replacement resets both live ranges, retaining separate palettes/appearance.
jobs.start_job(scene,'export'); assert jobs.active['process'] is None
finish()
assert modes.current(scene)=='2D' and not modes.ready(scene,'3D')
assert scene.frelled.scheme=='viridis' and abs(scene.frelled.brightness-.15)<1e-6
assert scene.frelled['live_low']==manifest['settings']['low']
assert scene.frelled['live_high']==manifest['settings']['high']
verify_slice('XY',40)
modes.request_mode(scene,'3D'); finish()
assert scene.frelled.scheme=='hot' and abs(scene.frelled.brightness+.1)<1e-6
assert scene.frelled['live_low']==manifest['settings']['low']
# Save-ready 2D example using trusted external startup from the real viewer.
modes.request_mode(scene,'2D')
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'work/viewer-checks/colour-2d/M33-colours.blend'),use_scripts=False)
scene=bpy.context.scene
assert modes.current(scene)=='3D' and modes.ready(scene,'3D') and not modes.ready(scene,'2D')
old_snapshot=modes.snapshot(scene)
modes.request_mode(scene,'2D'); finish()
assert modes.snapshot(scene)==old_snapshot
scene.frelled.brightness=0.; scene.frelled.contrast=1.; scene.frelled.scheme='viridis'
geometry.reset_live_range(scene); geometry.set_appearance(scene)
modes.project(scene,'XY'); scene.frame_set(40)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-2D-viewer.blend'))
report=dict(two_d_first_three_images=True,frames_and_positions=True,per_axis_memory=True,
    cancel_rollback=True,save_during_preparation=True,failure_rollback=True,shared_650_images=True,independent_appearance=True,
    timeline_restoration=True,replacement_preserves_appearance=True,save_reopen=True,
    older_three_d_first_upgrade=True,two_d_only_save_reopen=True,pngs_unchanged=True)
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('TWO_D_CHECKS_PASSED',flush=True)
