"""Small unattended viewport probe. Launched through the Stage 16 client."""
import json
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index('--')+1:]
out = Path(args[0])
if '--contained' in args:
    if sys.stdin.readline().strip() != 'FRELLED_START':
        raise RuntimeError('Worker was not assigned to its owning process tree.')
bpy.context.preferences.use_preferences_save = False


def capture():
    try:
        scene = bpy.context.scene
        area = next(a for a in bpy.context.window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        cam = scene.objects.get('Camera')
        cam.location = (6, -6, 4)
        cam.rotation_euler = (-cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.camera = cam
        scene.render.resolution_x = scene.render.resolution_y = 128
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        with bpy.context.temp_override(area=area, region=region):
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.shading.type = 'MATERIAL'
            area.spaces.active.overlay.show_overlays = False
            bpy.context.view_layer.update()
            bpy.ops.render.opengl(write_still=False, view_context=True)
            bpy.data.images['Render Result'].save_render(str(out/'probe.png'), scene=scene)
        (out/'probe.json').write_text(json.dumps(dict(success=True, background=bpy.app.background)))
    except Exception:
        (out/'probe.json').write_text(json.dumps(dict(success=False, error=traceback.format_exc())))
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(capture, first_interval=2.)
