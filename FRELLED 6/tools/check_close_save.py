"""Confirm native close-save behaviour on a disposable copy, never the real master."""
from pathlib import Path
import hashlib
import json
import shutil
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks/close-save'
OUT.mkdir(exist_ok=True)
path = OUT / 'FRELLED_v6.0.0_dev.blend'
shutil.copy2(ROOT/'work/viewer-checks/FRELLED_v6.0.0_asymmetric.blend', path)
bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
scene = bpy.context.scene
scene['frelled_dataset'] = 'close-save-test'
bpy.ops.mesh.primitive_cube_add()
report = dict(original_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), target=str(path))

def saved(_):
    report['saved_path'] = bpy.data.filepath
    report['saved_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    report['bypassed_suggestion'] = bpy.data.filepath == str(path)
    (OUT/'checks.json').write_text(json.dumps(report, indent=2))
bpy.app.handlers.save_post.append(saved)
step = 0

def tick():
    global step
    if step == 0:
        bpy.ops.ed.undo_push(message='Disposable close-save change')
        report['dirty'] = bpy.data.is_dirty
        (OUT/'before.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender('INVOKE_DEFAULT')
    elif step == 1:
        bpy.ops.screen.screenshot(filepath=str(OUT/'prompt.png'))
        bpy.context.window.event_simulate(type='RET', value='PRESS')
        bpy.context.window.event_simulate(type='RET', value='RELEASE')
    else:
        report['timeout'] = True
        (OUT/'checks.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender('EXEC_DEFAULT')
        return None
    step += 1
    return 4
bpy.app.timers.register(tick, first_interval=3)
