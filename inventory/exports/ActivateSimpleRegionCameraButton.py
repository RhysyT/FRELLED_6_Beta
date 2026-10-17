# Create or retreive a region camera. Most basic version possible, no animation.

# Script executed by : FRELLEDFigures.py

import bpy

# Internal scripts imported as functions
import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

import CheckCamera
imp.reload(CheckCamera)
from CheckCamera import checkcam

import CheckCamera
imp.reload(CheckCamera)
from CheckCamera import checkcam


# Run the script to setup the camera. First we need to know if we need a camera for the whole cube or a single region
# We will use the string 'None' to mean that no region was specified so we want to use the whole cube
# Using the variable None (not a string variable !) will mean that we were unable to specify a region and therefore we won't 
# run the script at all 
regname = None
reglist = selectedregions()

# Simplify syntax
FP = bpy.data.scenes['Blender Data'].figures_props
   
# Try and use the single selected region
if FP.camtarget == 'region':
    if len(reglist) == 1:
        regname = reglist[0].name
    
    if len(reglist) > 1:
        print('Too many regions selected ! Please deselect all but the region you want to use for the figures.')
        popup('Too many regions selected ! Please deselect all but the region you want to use for the figures.','Multiple regions selected !')


# If we've established the name of the region, we can set up the camera
if regname is not None:
    cameraexists = checkcam(regname)
    
    # If the camera doesn't exist, create it. Use simple default parameters by default, e.g. orthographic mode
    if cameraexists == False:
        cameratools(regname, 'createcam')
        # Set the view parameter so that we will automatically switch to the camera view (below)
        FP.enableview = True 
        
    # If the camera does exist, just retrieve its parameters and set them in the GUI (and also switch the view)
    if cameraexists == True:
        FP.updatecam = False
        viewfromcamera()
        cameratools(regname, 'updategui')
        
    # If called by the button directly, try to switch to the active camera view. To use the view3d operator, we must define the
    # context very rigorously, hence the separate function 
    if FP.enableview == True: 
        viewfromcamera()
                 
# The update functions of the camera parameters all set this to False, so here set it to True. This way when the user presses 
# the actual button the camera view should be enabled
FP.enableview = True   