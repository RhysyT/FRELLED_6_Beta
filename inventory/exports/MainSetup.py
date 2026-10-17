# Script to setup the GUIs. Runs automatically on loading the file thanks to enabling the "register" tickbox, with individual
# scripts having "register()" calls. This structure means the scripts all run correctly both when loaded and run automatically,
# and when called manually. 
# Previous versions had register() calls in this script instead, which didn't work very well.

import bpy

# Clear text editor search and replace strings
exec(bpy.data.texts['ClearTextSearchReplace.py'].as_string())
# Has to be executed here, while still in the scripts window. 
# *** Note that it seems to cause some problems with adding/displaying new properties in the other scripts. MAY be necessary to
# comment this one out before reloading FRELLED with any extra properties; after that, can re-enable this script, save the file
# and re-open. ***

# Ideally, scroll all the scripts to the top and position the cursor at the start. Unfortunately this runs fine when manually
# executed but refuses to work when called here
#exec(bpy.data.texts['ResetScriptPos.py'].as_string())

# Set up the main display tool panel
exec(bpy.data.texts['FRELLEDGUI.py'].as_string())

# Animate heightfields
exec(bpy.data.texts['AnimateHeightfield.py'].as_string())

# Animate mask visibility
exec(bpy.data.texts['AnimateMaskVisibility.py'].as_string())

# Set up the analysis tool panel
exec(bpy.data.texts['FRELLEDAnalysis.py'].as_string())

# Set up the figures tool panel
exec(bpy.data.texts['FRELLEDFigures.py'].as_string())

# Set up the developer tool panel
exec(bpy.data.texts['FRELLEDDeveloper.py'].as_string())

# Change to the FRELLED GUI
bpy.context.window.screen = bpy.data.screens['FRELLED']

# Run the modal views script
# For some reason the "exec" method doesn't work, have to use the alternative
#exec(bpy.data.texts['ModalViews.py'].as_string())
text = bpy.data.texts['ModalViews.py']
ctx = bpy.context.copy()
ctx['edit_text'] = text
bpy.ops.text.run_script(ctx)

# Auto-animation (only actually does anything if the AnimationControl files explicity enables animation)
exec(bpy.data.texts['ScriptedAnimation.py'].as_string())