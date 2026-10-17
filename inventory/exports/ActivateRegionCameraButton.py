# Run the script to setup the camera (Figures tab)

# Script executed by : FRELLEDFigures.py

import bpy

# Internal scripts imported as function
import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

import CheckCamera
imp.reload(CheckCamera)
from CheckCamera import checkcam

import CameraControl
imp.reload(CameraControl)
from CameraControl import cameratools

import ViewActiveCam
imp.reload(ViewActiveCam)
from ViewActiveCam import viewfromcamera

# First we need to know if we need a camera for the whole cube or a single region
# We will use the string 'None' to mean that no region was specified so we want to use the whole cube
# Using the variable None (not a string variable !) will mean that we were unable to specify a region and therefore we won't 
# run the script at all 
regname = None
reglist = selectedregions()

# Simplify syntax
FP = bpy.data.scenes['Blender Data'].figures_props
   
# In Region mode, try and use the single selected region (if no regions selected, do nothing)
if FP.camtarget == 'region':
    if len(reglist) == 1:
        regname = reglist[0].name
    
    if len(reglist) > 1:
        print('Too many regions selected ! Please deselect all but the region you want to use for the figures.')
        popup('Too many regions selected ! Please deselect all but the region you want to use for the figures.','Multiple regions selected !')
   
# In Cube mode, try to use the WholeCube object (if it exists) even if it isn't selected
if FP.camtarget == 'cube':
    regobname = CP.viewmode+'WholeCubeAxes_Outline'
    regob = bpy.data.objects.get(regobname)
    if regob is not None:
        regname = regobname
              
# Check that things are correctly parented. Assume to be True by default. Set to False whent he camera has to be created.
parentcheck = True

# If we've established the name of the region, we can set up the camera
if regname is not None:
    cameraexists = checkcam(regname)
    
    # If the camera doesn't exist, create it
    if cameraexists == False:
        parentcheck = False
        # In create mode the camera uses certain hard-coded default values, e.g. to use ortho mode
        cameratools(regname, 'createcam')
        # Now call cameratools in update mode to apply the settings from the GUI
        cameratools(regname, 'updatecam')
        # Also call the function to update the camera scaling
        exec(bpy.data.texts['CamscaleFunc.py'].as_string())
        # And finally apply the animation settings
        exec(bpy.data.texts['AnimatecamFunc.py'].as_string())
        
        # Now the camera exists, set the view parameter so we will switch to the camera view
        FP.enableview = True
        
        
    # If the camera already exists, just retrieve its parameters and set them in the GUI (and also switch the view)
    if cameraexists == True:
        FP.updatecam = False
        viewfromcamera()
        cameratools(regname, 'updategui')
       
    # If called by the button directly, try to switch to the active camera view. To use the view3d operator, we must define the
    # context very rigorously, hence this is given its own function to avoid duplicating tedious code 
    if FP.enableview == True: 
        viewfromcamera()

# It's not enough to call updatecam above, we must force it again here
if parentcheck == False:
    FPcamalt = FP.cam_alt
    FP.cam_alt = 0.0
    FP.cam_alt = FPcamalt
                 
# The update functions of the camera parameters all set this to False, so here set it to True. This way when the user presses 
# the actual button the camera view should be enabled
FP.enableview = True     