# Update background colour

# Script executed by : AnimateDisplayButton.py; FRELLEDFigures.py

import bpy

bpy.context.user_preferences.themes['Default'].view_3d.space.gradients.high_gradient = bpy.data.scenes['Blender Data'].figures_props.back_colour
bpy.data.worlds['World'].horizon_color = bpy.data.scenes['Blender Data'].figures_props.back_colour
bpy.data.worlds['World'].zenith_color  = bpy.data.scenes['Blender Data'].figures_props.back_colour
# DON'T alter the ambient colour, should keep this black ! If white, shaded materials (needed for heightfields) will saturate
# bpy.data.worlds['World'].ambient_color = bpy.data.scenes['Blender Data'].figures_props.back_colour
