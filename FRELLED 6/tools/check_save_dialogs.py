"""Invoke native Save dialogs in a disposable viewer, inspect suggestions, cancel."""
from pathlib import Path
import json
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'FRELLED_v6.0.0_asymmetric.blend'), use_scripts=False)
exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
scene = bpy.context.scene
scene['frelled_dataset'] = 'new-import-for-dialog-test'
state = {'step': 0, 'dialogs': []}

def tick():
    try:
        step = state['step']
        if step in (0, 2):
            bpy.ops.frelled.save('EXEC_DEFAULT', save_as=(step == 2))
        elif step in (1, 3):
            candidates = [(w, a) for w in bpy.context.window_manager.windows
                          for a in w.screen.areas if a.type == 'FILE_BROWSER']
            assert candidates, 'Save browser did not open'
            window, area = candidates[0]
            params = area.spaces.active.params
            assert params.filename == 'FRELLED_v6.0.0_asymmetric.blend', params.filename
            state['dialogs'].append(dict(action='Save' if step == 1 else 'Save As', filename=params.filename))
            with bpy.context.temp_override(window=window, area=area):
                bpy.ops.file.cancel()
        else:
            state['success'] = True
            (OUT / 'save-dialogs.json').write_text(json.dumps(state, indent=2))
            bpy.ops.wm.quit_blender()
            return None
        state['step'] += 1
        return 2
    except Exception:
        state['error'] = traceback.format_exc()
        (OUT / 'save-dialogs.json').write_text(json.dumps(state, indent=2))
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(tick, first_interval=3)
