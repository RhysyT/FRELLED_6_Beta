"""Audit a saved M33 viewer and its cached images in a fresh Blender process."""
from pathlib import Path
import json
import bpy
scene=bpy.context.scene
manifest=json.loads(scene['frelled_manifest'])
token=scene['frelled_dataset']
objects=[o for o in scene.objects if o.get('frelled_owner')==token]
assert len(objects)==3 and sum(len(o.data.polygons) for o in objects)==650
assert scene.frelled.log_scale and abs(scene.frelled.data_min-.001)<1e-8
assert scene.frelled.scheme=='GREY',scene.frelled.scheme
for paths in manifest['projections'].values():
    assert all(Path(path).is_file() for path in paths)
for image in bpy.data.images:
    if image.get('frelled_owner')==token:
        assert len(image.pixels)>0
        image.buffers_free()
out=Path(__file__).resolve().parents[1]/'work/viewer-checks/reopen.json'
out.write_text(json.dumps(dict(success=True,objects=3,slices=650,settings=True,all_images_decoded=True),indent=2))
print('VIEWER_REOPEN_OK')
