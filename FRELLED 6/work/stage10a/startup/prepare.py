"""Isolated normal-startup copy. Source blend and startup text stay untouched."""
from pathlib import Path
import bpy
OUT=Path(__file__).resolve().parent
OUT.mkdir(parents=True,exist_ok=True)
config=OUT/'config'; config.mkdir(exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==config.resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
bpy.ops.wm.save_userpref()
bootstrap=bpy.data.texts['FRELLED_startup.py']
prefix="import bpy\nfrom pathlib import Path\nassert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path("+repr(str(config))+"), 'Unexpected config'\nbpy.context.preferences.use_preferences_save=False\n"
source=bootstrap.as_string()
bootstrap.clear(); bootstrap.write(prefix+source)
bootstrap.use_module=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'normal-startup.blend'))
