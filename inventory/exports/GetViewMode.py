# Find which viewing mode we're in, e.g. ‘PERSP’, ‘ORTHO’, or ‘CAMERA’

# Script imported as function(s) in FRELLEDAnalysis.py; GenerateRegionMapButton.py

import bpy

def getviewtype():
    # Try to switch to the active camera view. First define the context :
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            viewingarea = area
            break               # For some reason it must be the first appropriate area so stop the for loop here

    for region in area.regions:
        if region.type == "WINDOW":
            viewingregion = region
            break

    space = viewingarea.spaces[0]

    viewcontext = bpy.context.copy()
    viewcontext['area'] = viewingarea
    viewcontext['region'] = viewingregion
    viewcontext['space_data'] = space
            
    # Return the current viewing mode
    return viewingarea.spaces[0].region_3d.view_perspective