"""Suppress first-run UI only in the asserted isolated test configuration."""
import os
from pathlib import Path
import bpy

root=Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==root/'config'
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
bpy.ops.wm.save_userpref()
