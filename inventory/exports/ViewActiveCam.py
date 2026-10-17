# Switch 3D view to the current active camera. Does nothing if no active camera set

# Script imported as function(s) in ActivateRegionCameraButton.py; FRELLEDAnalysis.py; FRELLEDFigures.py; 
# RenderRegionCameraButton.py; ScriptedAnimation.py

import bpy

def viewfromcamera():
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
            
    try:
        # Don't use the operator - this is a toggle, which we don't want
        #bpy.ops.view3d.viewnumpad(type='CAMERA')
        viewingarea.spaces[0].region_3d.view_perspective = 'CAMERA'
        return True
    except:
        return False
        pass