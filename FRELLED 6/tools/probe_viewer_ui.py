"""One-shot GUI validation of Blender's existing left sidebar configuration."""
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks'
OUT.mkdir(parents=True, exist_ok=True)

class FRELLED_PT_probe(bpy.types.Panel):
    bl_label = 'Main display settings'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Display'

    def draw(self, context):
        self.layout.label(text='Select FITS file to view')
        self.layout.operator('wm.path_open', text='Load data')

bpy.utils.register_class(FRELLED_PT_probe)

def check():
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    area.spaces.active.show_region_ui = True
    region = next(r for r in area.regions if r.type == 'UI')
    with bpy.context.temp_override(area=area, region=region):
        if region.alignment != 'LEFT':
            bpy.ops.screen.region_flip()
    print('SIDEBAR_LEFT', region.alignment, flush=True)
    return None

def capture():
    bpy.ops.screen.screenshot(filepath=str(OUT / 'sidebar-probe.png'))
    bpy.ops.wm.quit_blender()

bpy.app.timers.register(check, first_interval=1)
bpy.app.timers.register(capture, first_interval=4)
