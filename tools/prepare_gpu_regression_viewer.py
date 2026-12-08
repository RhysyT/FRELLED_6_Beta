"""Build a fresh M33 Direct GPU fixture inside the current regression run."""
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector
from regression_paths import input_fits, work, save_project

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import jobs, modes, project_folder, runtime

OUT = work('fixtures/gpu')
OUT.mkdir(parents=True, exist_ok=True)
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene['frelled_code_root'] = str(REPO/'FRELLED 6')
startup = bpy.data.texts.new('FRELLED_startup.py')
startup.write((REPO/'FRELLED 6/viewer/startup.py').read_text())
startup.use_module = True
project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
scene.frelled.filepath = str(input_fits('M33.fits'))
scene.render.engine = 'BLENDER_EEVEE'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
runtime.configure_render_defaults(scene)
jobs.start_job(scene, 'auto')
deadline = time.monotonic()+240
while jobs.active or modes.active_build:
    assert time.monotonic() < deadline, scene.frelled.status
    jobs.poll_job()
    modes.poll()
    time.sleep(.01)
assert scene.get('frelled_dataset') and modes.current(scene) == '3D', scene.frelled.status
assert scene.frelled_encoding.renderer == 'GPU'
assert scene.frelled.intensity_shading == 'ACCUMULATION'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'MATERIAL'
            nz, ny, nx = json.loads(scene['frelled_manifest'])['shape']
            view = area.spaces.active.region_3d
            view.view_location = (nx/2, nz*scene.frelled.spectral_stretch/2, ny/2)
            view.view_rotation = Vector((.45, -1, .6)).to_track_quat('Z', 'Y')
            view.view_distance = max(nx, ny, nz*scene.frelled.spectral_stretch)*1.6
            view.view_perspective = 'ORTHO'
assert save_project(filepath=str(OUT/'viewer.blend')) == {'FINISHED'}
(OUT/'checks.json').write_text(json.dumps(dict(success=True, checks=[
    'Default automatic M33 load', 'GPU and Standard defaults', 'Fresh project and saved viewer'])))
