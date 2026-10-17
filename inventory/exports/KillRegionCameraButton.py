# Removes all cameras and their associated empties for the currently selected regions. Also deletes the cameras/empties set up
# for the whole cube, if no regions are selected and Cube mode is enabled

# Script executed by : FRELLEDFigures.py

import bpy

# Internal script imported as function
import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props


# Get list of selected regions
reglist = selectedregions()

# Generate list to hold the objects we will delete
objectstodelete = []

# Also need a list of the camera data to delete. Like materials, have to remove these separately or we get naming conflicts
camdatatodelete = []

# In case we have at least one region selected, we can get the names of the objects to delete in a standard way
if len(reglist) >= 1:
    for thisreg in reglist:
        regprefix = thisreg.name.split('_Region')[0]
        for ob in bpy.data.objects:
            if ob.name in [regprefix+'_Camera', regprefix+'_RotEmpty', regprefix+'_MainEmpty']:
                objectstodelete.append(ob)
                
                # If the object is a camera, also add its camera data to the list
                if '_Camera' in ob.name:
                    camdatatodelete.append(ob.data)
                
# In the case that no regions are selected, provided Cube mode is enabled, specify the Cube cameras and empties as long as they
# exist. Slightly different way of getting the objects as above, just a bit easier for this case
if len(reglist) == 0:
    if FP.camtarget == 'cube':
        for obname in ['MainCube_Camera', 'MainCube_RotEmpty', 'MainCube_MainEmpty']:
            ob = bpy.data.objects.get(obname)
            if ob is not None:
                objectstodelete.append(ob)
                
                # As above, if a camera, add its data to the list of camera date to delete
                if 'Camera' in ob.name:
                    camdatatodelete.append(ob.data)
        
        
# We have both cameras and empties, so we need to remove both the camera data and the objects
obs  = bpy.data.objects
cams = bpy.data.cameras

# First remove the camera data
for cam in camdatatodelete:
    cams.remove(cam,do_unlink=True)

# Now we can safely remove the objects
for ob in objectstodelete:
    obs.remove(ob,do_unlink=True) 