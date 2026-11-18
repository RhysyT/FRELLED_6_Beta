"""Generate and audit the release layout copy. Never save the input blend."""
import json
from pathlib import Path
import sys
import bpy

source, target, receipt = map(Path, sys.argv[sys.argv.index('--') + 1:])
assert source.resolve() != target.resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.open_mainfile(filepath=str(source), use_scripts=False)
for text in list(bpy.data.texts):
    bpy.data.texts.remove(text)
for scene in bpy.data.scenes:
    for key in ('frelled_code_root', 'frelled_project'):
        if key in scene:
            del scene[key]
    assert not scene.get('frelled_dataset'), 'Release layout contains a loaded cube'
assert not bpy.data.texts
external = list(bpy.utils.blend_paths(absolute=True))
assert not external, 'Release layout has external references: ' + repr(external)
bpy.ops.wm.save_as_mainfile(filepath=str(target), check_existing=False)
receipt.write_text(json.dumps(dict(script_free=True, external_paths=external,
    scenes=len(bpy.data.scenes), objects=len(bpy.data.objects)), indent=2)+'\n', encoding='utf-8')
