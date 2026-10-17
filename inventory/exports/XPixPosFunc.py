# Set the cursor based on the x pixel value in the GUI

# Script executed by : FRELLEDAnalysis.py

import bpy

bpy.context.scene.update()

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Get the 3D space to access the cursor position
for thing in bpy.context.window.screen.areas:
    if thing.type == 'VIEW_3D':
        space = thing 

space.spaces[0].cursor_location[0] = AP.xx 

# In 2D mode we also need to set the frame
if bpy.context.scene.name == '2D':
    viewlayers = bpy.data.scenes['2D'].layers
    projection = None
    
    # The scene doesn't always update the visible layers fast enough for this function to get them correctly, no matter how
    # many scene updates are called. Therefore we also use a property value which is set explicitly whenever this is required.
    # If it isn't set, try and do things the usual way :
    if AP.ForceProjection == 'None':   
        if viewlayers[0] == True:
            projection = 'XY'
        if viewlayers[1] == True:
            projection = 'XZ'
        if viewlayers[2] == True:
            projection = 'ZY'
            
    # But if it is set, use that for the projection instead
    if AP.ForceProjection != 'None':
        projection = AP.ForceProjection

    # The x pixel only affects the frame if we've viewing the ZY projection
    if projection == 'ZY':
        bpy.context.scene.frame_current = int(AP.xx)
        AP.thisframe = str(AP.xx)
        # This parameter is used in ThreeDViewAuto, which is run modally. That script resets the parameter to 'None' when done, 
        # preventing it from being contiously set.
        
    # Reset the ForceProjection parameter
    AP.ForceProjection = 'None'