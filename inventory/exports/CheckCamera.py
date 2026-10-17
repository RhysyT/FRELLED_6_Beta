# Check if a camera already exists for a specified region, for making figures

# Script imported as function(s) in ActivateRegionCameraButton.py; ActivateSimpleRegionCameraButton.py; CamerapropsFunc.py;
# FRELLEDFigures.py

import bpy
import numpy

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
# FP is set later, otherwise the Figures script (which imports this one) will not run

# Requires only region name as input
def checkcam(regname):
	
    # Specify the names of the camera and its empties, based on the provided region name. This is done differently depending on
    # whether we use region or cube mode.
    # Cube mode :  
    if bpy.data.scenes['Blender Data'].figures_props.camtarget == 'cube':
        cameraname = 'MainCube_Camera'
        mainempnme = 'MainCube_MainEmpty'
        rotempname = 'MainCube_RotEmpty'
    # Region mode - requires a selected region : 
    if bpy.data.scenes['Blender Data'].figures_props.camtarget == 'region' and regname != 'None':
        cameraname = regname.split('_Region')[0]+'_Camera'
        mainempnme = regname.split('_Region')[0]+'_MainEmpty'
        rotempname = regname.split('_Region')[0]+'_RotEmpty'
		
    # Try and get the camera and its two empties
    canpdate = True
    camera = bpy.data.objects.get(cameraname)
    MainEmpty = bpy.data.objects.get(mainempnme)
    PivotEmpty = bpy.data.objects.get(rotempname)
    
    # If any don't exist, set a flag that update mode not possible
    if camera is None:
        print(regname,'does not have a camera !')
        return False
    if MainEmpty is None:
        print('Camera does not have a positional marker !')
        return False		
    if PivotEmpty is None:
        print('Camera does not have a rotational marker !')
        return False
    
    # If everything is fine, return True
    if (camera is not None) and (MainEmpty is not None) and (PivotEmpty is not None):
        return True
		