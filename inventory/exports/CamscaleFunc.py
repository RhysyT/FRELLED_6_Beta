# Scale the camera's control empty and adjust the distance limits accordingly (Figures tab)

# Script executed by : ActivateRegionCameraButton.py; FRELLEDFigures.py

import bpy

FP = bpy.data.scenes['Blender Data'].figures_props

# Only do anything to the camera if enabled - sometimes we just need to alter the GUI values, not the camera/empty itself
if FP.updatecam == True:
    # Get the active camera object
    activecam = bpy.context.scene.camera
    
    # Get the parent empty, depending on the name of the camera
    camname = activecam.name.split('_Camera')[0]
    empname = camname+'_MainEmpty'
    
    scalemp = bpy.data.objects.get(empname)
    
    if scalemp is not None:
        scalemp.scale[0] = FP.regcam_scale
        scalemp.scale[1] = FP.regcam_scale
        scalemp.scale[2] = FP.regcam_scale
        
        # We also need to set the camera clipping so that we can always see the whole data, depending on camera distance 
        camdata = bpy.data.cameras[activecam.name]
        
        # Can't just use .location because of parenting, need true world coordinates
        camloc = activecam.matrix_world.to_translation()
        emploc = scalemp.matrix_world.to_translation()
        distance = (camloc - emploc).length
        
        # Double the clipping distance to be on the safe side
        camdata.clip_end = distance * 2.0