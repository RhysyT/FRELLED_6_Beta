# Animate camera rotation

# Script executed by : ActivateRegionCameraButton.py; FRELLEDFigures.py

import bpy
import imp

# Internal scripts imported as functions
import CameraControl
imp.reload(CameraControl)
from CameraControl import cameratools

import PopUpError
imp.reload(PopUpError)
from PopUpError import popup

# For reasons unknown, getting CameraControl to set up the parenting between the objects in the camera rig is insanely
# difficult. However, when called from the camprops_func update function, it works fine. So call this here as well, so that 
# animation works as expected
exec(bpy.data.texts['CamerapropsFunc.py'].as_string())
# NOTE : The parenting problem might be something as simple as having the camera rig not correctly visible when parenting, or
# it might be related to the weird problem where we can't create objects in the file correctly. "See Minor Bugs 4.txt".
    
FP = bpy.data.scenes['Blender Data'].figures_props

# Note : while "regname" is used in other scripts, using it here can cause conflicts, hence the different variable name to
# usual
regioname = None

# Only proceed if we're allowed to (this is disabled when loading a display file, for example)
if FP.updatecam == True:
    # First determine if we're using a region or the whole cube
    if FP.camtarget == 'cube':
        regobname = CP.viewmode+'WholeCubeAxes_Outline'
        regob = bpy.data.objects.get(regobname)
        if regob is not None:
            regioname = regobname      
        
    if FP.camtarget == 'region':
        reglist = selectedregions()       
        # Try and use the single selected region
        if bpy.data.scenes['Blender Data'].figures_props.camtarget == 'region':
            if len(reglist) == 1:
                regioname = reglist[0].name
            
            if len(reglist) > 1:
                print('Too many regions selected ! Please deselect all but the region you want to use for the figures.')
                popup('Too many regions selected ! Please deselect all but the region you want to use for the figures.','Multiple regions selected !')
    
    
    # We only need the name of the empty to animate
    mainempnme = None
    if FP.camtarget == 'cube' and regioname is not None:
        mainempnme = 'MainCube_MainEmpty'
    if FP.camtarget == 'region' and regioname is not None:
        mainempnme = regioname.split('_Region')[0]+'_MainEmpty'

    # Only proceed if we found an empty to retrieve
    if mainempnme is None:
        popup('Could not find the rotation pivot ! Ensure a region is selected and try again', 'Main empty not found !')
        print('Setting the camera animation requires an empty which has not been found. The most likely cause of this is that a region has not been selected - check this and try again.')
    
    if mainempnme is not None:
        MainEmpty = bpy.data.objects.get(mainempnme)
    
        if MainEmpty is None:
            print('Empty not found ! Something has gone horribly wrong with the camera setup, sorry...')

        # If we want the camera to rotate, we animate the rotation of the Main Empty, ignoring the user's azimuth setting
        # (altitude is handled by the pivot so is unaffected)
        if MainEmpty is not None and FP.frame_rotate > 0: 
            # Remove all existing animation data, otherwise changing the rotation time may cause ugly conflicts
            MainEmpty.animation_data_clear()  
            MainEmpty.rotation_euler = (0.0, 0.0, 0.0)
            MainEmpty.keyframe_insert("rotation_euler", frame=1) # assuming rotation_mode being euler by default
            MainEmpty.rotation_euler = (0.0, 0.0, numpy.radians(-359.99))
            MainEmpty.keyframe_insert("rotation_euler", frame=FP.frame_rotate)
            
            # Linear interpolation between keyframes
            for fc in MainEmpty.animation_data.action.fcurves:
                fc.extrapolation = 'LINEAR'
                
        # If we want to disable rotation, we still need to clear any existing keyframe data and set the rotation
        if MainEmpty is not None and FP.frame_rotate == 0: 
            # Remove all existing animation data, otherwise changing the rotation time may cause ugly conflicts
            MainEmpty.animation_data_clear()
            # Call the update function
            cameratools(regioname, 'updatecam')     