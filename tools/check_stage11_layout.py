"""Bounded checks for the Stage 11 layout revision and editable font path."""
import json
import os
from pathlib import Path
import shutil
import sys

import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import figures, project_folder, saving, work_paths
OUT = work_paths.directory('Layout checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
source = Path(os.environ['FRELLED_LAYOUT_FIXTURE'])
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(source), use_scripts=False)
s = bpy.context.scene
project_folder.set_directory(s, str(OUT/'Project'), adopt=False)
figures.apply(s)
p = s.frelled_figures
checks = []

def check(label, result):
    assert result, label
    checks.append(label)
    print('PASS: '+label, flush=True)

check('Existing packed fonts populate the new font entry', p.font and p.font_path == p.font.filepath)
p.font_path = 'C:/Windows/Fonts/times.ttf'
check('Entering a font path applies and packs the font for all scene text',
      p.font.name.startswith('Times') and p.font.packed_file and not p.font_error and
      all(ob.data.font == p.font for ob in s.objects if ob.type == 'FONT'))
font = p.font
p.font_path = str(OUT/'missing-font.ttf')
check('An invalid font path retains the active font and reports the problem', p.font == font and bool(p.font_error))
assert bpy.ops.frelled.figure_font(filepath='C:/Windows/Fonts/arial.ttf') == {'FINISHED'}
check('Font browser selection updates the path and current-font label source',
      p.font.name.startswith('Arial') and p.font_path.endswith('arial.ttf') and not p.font_error)

# Use a project-local source, then remove only this disposable copy. The packed
# font must remain usable when Save As remaps the new entry to another project.
project_font = OUT/'Project/Assets/Fonts/layout.ttf'
project_font.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2('C:/Windows/Fonts/times.ttf', project_font)
p.font_path = str(project_font)
assert p.font.packed_file and not p.font_error
project_font.unlink()
first = OUT/'Project/layout.blend'
assert saving.save_project(str(first), show_save_modified_images_dialog=False) == {'FINISHED'}
second = OUT/'Copied/layout.blend'
assert saving.save_project(str(second), show_save_modified_images_dialog=False) == {'FINISHED'}
bpy.ops.wm.open_mainfile(filepath=str(second), use_scripts=False)
s = bpy.context.scene
figures.apply(s)
p = s.frelled_figures
check('Packed font survives project Save As and reopen after its source is removed',
      p.font and p.font.packed_file and not p.font_error and
      all(ob.data.font == p.font for ob in s.objects if ob.type == 'FONT'))
check('Font source and entry remap together without reloading the missing source',
      Path(p.font_path).is_relative_to(second.parent) and p.font_path == p.font_source)

(OUT/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks,saved_viewer=str(second)),indent=2)+'\n')
print('LAYOUT_CHECKS_COMPLETE',len(checks),flush=True)
