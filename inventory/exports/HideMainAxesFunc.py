# Hide the main FITS axes

# Script executed by : FRELLEDAnalysis.py

import bpy

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props  

if bpy.context.scene.name == '2D':
    if AP.hide_main_axes == True:
        # Check that at least one other layer is visible besides the axes layer
        nvisible = 0
        for layvisible in bpy.data.scenes['2D'].layers:
            if layvisible == True:
                nvisible = nvisible + 1
        # As long as some other layer is visible, disable the axes layer
        if nvisible > 1:
           bpy.data.scenes['2D'].layers[4] = False
           
    # Making axes layer visible is much simpler, no need for any checks
    if AP.hide_main_axes == False:
        bpy.data.scenes['2D'].layers[4] = True