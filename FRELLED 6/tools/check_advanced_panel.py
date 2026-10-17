"""Inspect the lower panel in an isolated configuration, without exporting data."""
from pathlib import Path
import json
import time
import hashlib
import os
import bpy
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/advanced'
real_preferences=Path(os.environ['APPDATA'])/'Blender Foundation/Blender/5.2/config/userpref.blend'
original_hash=hashlib.sha256(real_preferences.read_bytes()).hexdigest()
phase=0

def check():
    global phase
    area=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
    if phase==0:
        region=next(r for r in area.regions if r.type=='UI')
        with bpy.context.temp_override(area=area,region=region):
            bpy.ops.view2d.scroll_down(page=True)
        phase=1; return 3
    bpy.ops.screen.screenshot(filepath=str(OUT/'Advanced-options-ui.png'))
    assert hashlib.sha256(real_preferences.read_bytes()).hexdigest()==original_hash
    (OUT/'isolated-ui.json').write_text(json.dumps(dict(success=True,real_preferences_hash=original_hash,
        configuration=os.environ['BLENDER_USER_RESOURCES']),indent=2))
    bpy.ops.wm.quit_blender()
    return None
bpy.app.timers.register(check,first_interval=5)
