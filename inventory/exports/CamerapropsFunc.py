# Update all camera properties (Figures tab)

# Script executed by : AnimatecamFunc.py; FRELLEDFigures.py

import bpy

# Internal scripts imported as functions
import CheckCamera
imp.reload(CheckCamera)
from CheckCamera import checkcam

import CameraControl
imp.reload(CameraControl)
from CameraControl import cameratools

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions


# Simplify syntax
FP = bpy.data.scenes['Blender Data'].figures_props

FP.enableview = False

regname = None
reglist = selectedregions()

   
# In region mode, try and use the single selected region
if bpy.data.scenes['Blender Data'].figures_props.camtarget == 'region':
    if len(reglist) == 1:
        regname = reglist[0].name
        
    if len(reglist) > 1:
        print('Too many regions selected ! Please deselect all but the region you want to use for the figures.')
        popup('Too many regions selected ! Please deselect all but the region you want to use for the figures.','Multiple regions selected !')


# In cube mode, try and use the cube outline
if bpy.data.scenes['Blender Data'].figures_props.camtarget == 'cube':
    regobname = CP.viewmode+'WholeCubeAxes_Outline'
    regob = bpy.data.objects.get(regobname)
    if regob is not None:
        regname = regobname
      
       
# Check if the region has a camera
if regname is not None:
    cameraexists = checkcam(regname)

    # If the camera exists, then run the cameratools script to update the properties  
    if cameraexists == True:
        #FP.updatecam = False # Really no idea why this was included, it would stop the update happening !
        cameratools(regname, 'updatecam')