"""One M33 UI screenshot, no performance sampling or saved viewer changes."""
from pathlib import Path
import json
import bpy

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/colour-2d'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-colours.blend'),use_scripts=True)

def capture():
    import viewer
    scene=bpy.context.scene
    scene.frelled.scheme='viridis'
    scene.frelled.brightness=0; scene.frelled.contrast=1
    scene.frelled.opacity=.1; scene.frelled.clip_alpha=0
    viewer.geometry.reset_live_range(scene)
    viewer.geometry.set_appearance(scene)
    bpy.app.timers.register(screenshot,first_interval=3)

def screenshot():
    bpy.ops.screen.screenshot(filepath=str(OUT/'M33-colour-ui.png'))
    (OUT/'ui.json').write_text(json.dumps(dict(scheme=bpy.context.scene.frelled.scheme,
        schemes=len(bpy.context.scene.frelled.bl_rna.properties['scheme'].enum_items),
        selection_outlines=all(a.spaces.active.overlay.show_outline_selected
            for a in bpy.context.screen.areas if a.type=='VIEW_3D')),indent=2))
    bpy.ops.wm.quit_blender()

bpy.app.timers.register(capture,first_interval=8)
