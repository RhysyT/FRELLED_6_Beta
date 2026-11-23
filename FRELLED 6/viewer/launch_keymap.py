"""Select Blender's bundled 2.7 keymap for this launcher session only."""
from pathlib import Path
import bpy

# Set this before changing the keymap so Blender cannot autosave preferences.
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.rotation_angle = 5
preset = Path(bpy.utils.preset_find('Blender_27x', 'keyconfig'))
if (bpy.context.window_manager.keyconfigs.active.name != 'Blender_27x'
        and not bpy.utils.keyconfig_set(str(preset))):
    raise RuntimeError('Could not activate the bundled Blender 2.7 keymap.')
print('FRELLED: Blender 2.7 keymap active for this session.', flush=True)
