"""Construct a script-free startup template from the clean development layout."""
import sys
import bpy

source, target = sys.argv[sys.argv.index('--')+1:]
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.open_mainfile(filepath=source,use_scripts=False)
for text in list(bpy.data.texts):
    if text.use_module:
        bpy.data.texts.remove(text)
for scene in bpy.data.scenes:
    if 'frelled_code_root' in scene:
        del scene['frelled_code_root']
    # A startup template must not carry a project identity into a new viewer.
    for key in ('frelled_project',):
        if key in scene:
            del scene[key]
# Template construction has no registered viewer/project-save hooks. Actual
# user-project saves in this batch use viewer.saving.save_project.
bpy.ops.wm.save_as_mainfile(filepath=target,check_existing=False)
