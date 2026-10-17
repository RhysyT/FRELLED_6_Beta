"""Inspect the revised panels using an existing populated test viewer."""
from pathlib import Path
import json
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/viewer-checks'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'live-controls/M33-live.blend'), use_scripts=True)

def check():
    import viewer
    bpy.ops.screen.screenshot(filepath=str(OUT/'ui-revision.png'))
    result = dict(panels=[viewer.ui.FRELLED_PT_main.bl_label, viewer.ui.FRELLED_PT_loading.bl_label],
                  property_tooltips={name: viewer.ui.FRELLED_Settings.bl_rna.properties[name].description
                                     for name in ('lower_cut', 'upper_cut', 'base_colour', 'brightness', 'contrast')})
    (OUT/'ui-revision.json').write_text(json.dumps(result, indent=2))
    bpy.ops.wm.quit_blender()
    return None
bpy.app.timers.register(check, first_interval=20)
