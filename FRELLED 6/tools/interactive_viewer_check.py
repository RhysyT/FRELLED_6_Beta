"""Capture live input checks; external JSON requests only capture/save/quit."""
from pathlib import Path
import json
import time
import bpy
OUT=Path(__file__).resolve().parents[1]/'work/viewer-checks'
command=OUT/'ui-command.json'
command.write_text('{}')
last=None
started=time.monotonic()

def tick():
    global last
    request=json.loads(command.read_text())
    if request.get('id') != last:
        last=request.get('id')
        if request.get('action')=='quit':
            bpy.ops.wm.quit_blender(); return None
        if request.get('action')=='save':
            bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
        if request.get('action') in {'save','capture'}:
            area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
            region=next(r for r in area.regions if r.type=='UI')
            bpy.ops.screen.screenshot(filepath=str(OUT/'interactive.png'))
            result=dict(sidebar=area.spaces.active.show_region_ui,width=region.width,
                        toolbar=area.spaces.active.show_region_toolbar,shading=area.spaces.active.shading.type)
            (OUT/'interactive.json').write_text(json.dumps(result))
            print('INTERACTIVE',result,flush=True)
    if time.monotonic()-started>600:
        bpy.ops.wm.quit_blender(); return None
    return .5

bpy.app.timers.register(tick,first_interval=2)
