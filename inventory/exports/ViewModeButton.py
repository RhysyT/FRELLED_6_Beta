# Operation of the viewmode selector button. Extra functionality required beyond simply chanign the scene : generates list of
# region visibilities (2D mode automatically hides them depending on their position and the current frame).

# Script executed by : FRELLEDGUI.py

import bpy

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props

# Get the current scene and the one we want to change to
oldscene = str(bpy.context.scene.name)
newscene = str(CP.viewmode)

# If we're currently in 3D, generate a list of the region visibilities. This will allow us to re-enable those when we switch
# back from 2D mode later on, without having to set all regions to the same visibility mode
if oldscene == '3D':
    exec(bpy.data.texts['GetRegVis.py'].as_string())
    
# If we're changing back to 3D mode, again set the region visibilities, but this now operates a bit differently - it will
# append all the newly created regions to the list, leaving any which are in the list unchanged.
# Also set a special parameter that's used by the AnimatedMaskVisibility background script. This will tell it to restore the 
# original visibilities, as long as the list exists
if oldscene == '2D':
    exec(bpy.data.texts['GetRegVis.py'].as_string())
    CP.mode_change = True

# Change to the new scene
bpy.context.screen.scene = bpy.data.scenes[newscene]    


# Set sparse sampling off in 2D mode
if CP.viewmode == '2D':
    CP.sparse_sample = 0
    
# Set sparse sampling to default value in 3D mode. If user wants something else, they'll be looking at the setting anyway
if CP.viewmode == '3D':
    CP.sparse_sample = 1
    
    
# Automatically hide the regions based on current frame ONLY in 2D mode, and ONLY if an image has actually been loaded
if CP.viewmode == '2D':
    # Set auto hide off by default
    CP.auto_hide = False
    # Go through all projections. Enable auto-hide if any image textures found
    projlist = ['XY', 'XZ', 'ZY']
    for proj in projlist:
        texname = 'Image_'+proj+'_2D_'+str(0).zfill(3)
        tex = bpy.data.textures[texname]
        if tex.image != None:
            CP.auto_hide = True
# Always disable auto-hide in 3D mode    
if CP.viewmode == '3D':
    CP.auto_hide = False
    
# Advance and rewind the current frame by one, so as to run the AnimateMaskVisibility script so that the regions will be
# correctly visible
bpy.context.scene.frame_current = bpy.context.scene.frame_current + 1
bpy.context.scene.frame_current = bpy.context.scene.frame_current - 1

# Don't reset mode_change here, that needs to be done in the Animate script - if done here it seems to interfere with it 