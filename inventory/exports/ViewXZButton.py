# Operation of the XZ button in the Analysis tab

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal scripts imported as functions
import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props


# XZ projection. To use the view3d operator, we must define the context very rigorously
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


# Now we can actually use the operator to alter the view. We have to disable the modal views so that the frame can be changed 
# correctly, but we do NOT need to re-enable it : this happens automatically from the AnimateMask script
bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False
bpy.ops.view3d.viewnumpad(type='TOP')

bpy.context.scene.update()

# Special case. In 2D mode, if we have only one region selected, set the frame to put the display at its centre.
# Since the modal views script restricts the frame range according to each projection, it's essential to alter the view BEFORE 
# updating the frame.
if bpy.context.scene.name == '2D':
    reglist = selectedregions()
    if len(reglist) == 1:
        # Get the object's coordinates
        thisreg = reglist[0]
        ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisreg)
        
        # Set the frame
        bpy.context.scene.frame_current = int(oz)
        
        # The above doesn't always work. A better method is to set a property that ThreeDViewAuto is watching, which will set 
        # the frame in that (modal) script :
        AP.thisframe = str(int(oz))
        # This is then reset by the modal script to be prevent it from being continuously set.        
        
    # If we have no or multiple regions selected, go to the centre frame and centre the cursor
    if len(reglist) != 1:
        sizex, sizey, sizez, stretchfac = getstretch('allcubesize')
        
        # Set the ForceProjection parameter, so the GUI values will definitely update the frame correctly (layers are not 
        # always updated reliably enough to get the projection correctly). Property is reset by the GUI buttons, hence we 
        # update it before each call.
        AP.ForceProjection = 'XZ'
        AP.xx = int( (float(sizex)/2.0)  )
        AP.ForceProjection = 'XZ'
        AP.yy = int( (float(sizey)/2.0)  )
        AP.ForceProjection = 'XZ'
        AP.zz = int( (float(sizez)/2.0)  )
        
        bpy.context.scene.update()  
    
    bpy.context.scene.update() 

# Re-enable modal views
bpy.data.scenes['Blender Data'].custom_props.use_modal_views = True