"""Read saved control choices in a fresh Blender process."""
import json
import os
from pathlib import Path
import sys
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
BASE = Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert not BASE.is_relative_to(REPO)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == BASE/'config'
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(BASE/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(BASE/'settings.json')
bpy.context.preferences.use_preferences_save = False
sys.path.insert(0, str(REPO/'FRELLED 6'))
bpy.ops.wm.open_mainfile(filepath=str(BASE/'Persistent/viewer.blend'), use_scripts=False)
import viewer
viewer.register()
from viewer import blender_controls as controls, diagnostics
expected = json.loads((BASE/'expected.json').read_text())
assert controls.snapshot() == expected, (controls.snapshot(), expected)
print('FRESH_PROCESS_LOG_MARKER', flush=True)
diagnostics.drain()
assert 'FRESH_PROCESS_LOG_MARKER' in Path(expected['log_path']).read_text()
assert bpy.context.scene.frelled_management.warning_enabled
assert bpy.context.scene.frelled_safety
viewer.unregister()
(BASE/'restart-checks.json').write_text(json.dumps({'saved_checkboxes_and_path': True, 'logging_resumed': True}))
print('FRESH_PROCESS_CONTROLS_OK', flush=True)
