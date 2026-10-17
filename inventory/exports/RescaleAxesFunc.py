# Rescales the axes labels for the whole cube

# Script executed by : FRELLEDAnalysis.py

import bpy

#Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props 

# Only try and rescale everything if allowed
if AP.dorescale == True:
    viewmode = CP.viewmode
    
    # Go through all objects and find all the ones which are axis labels for the whole cube
    for ob in bpy.data.objects:
        if viewmode+'WholeCubeAxes' in ob.name:
            
            # For WCS :
            if '_RALabel' in ob.name or '_DecLabel' in ob.name or '_VelocityLabel' in ob.name:
                ob.scale[0], ob.scale[1], ob.scale[2] = AP.axscale, AP.axscale, AP.axscale
                
            # Pixel coordinates :
            if '_xLabel' in ob.name or '_yLabel' in ob.name or '_zLabel' in ob.name:
                ob.scale[0], ob.scale[1], ob.scale[2] = AP.axscale, AP.axscale, AP.axscale