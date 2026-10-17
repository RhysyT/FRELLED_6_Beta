# Set the font scale for the selected regions

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal script imported as a function
import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions
from GetRegList import unselectedregions
from GetRegList import getallregions

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props 

if CP.doupdatescales == True:
    # For now just do the selected regions. Not sure of the best way to handle the whole cube yet.
    reglist = selectedregions()
    if len(reglist) >= 1:
        for reg in reglist:
            for ob in bpy.data.objects:
                # Regular axes
                if reg.name in ob.name:
                    # 1) WCS
                    if 'Axes_DecLabel_' in ob.name or 'Axes_RALabel_' in ob.name or 'VelocityLabel' in ob.name or 'ColourBarLabel' in ob.name:
                        ob.scale = ((AP.fscale, AP.fscale, AP.fscale))
                    # 2) Pixel axes
                    if 'Axes_xLabel_' in ob.name or 'Axes_yLabel_' in ob.name or 'Axes_zLabel_' in ob.name:
                        ob.scale = ((AP.fscale, AP.fscale, AP.fscale))
                
                # Renzograms use a slightly different naming syntax
                if reg.name.split('_RegionWire')[0] in ob.name and 'Renzogram' in ob.name:
                    if 'VelocityLabel' in ob.name  or 'ColourBarLabel' in ob.name:
                        ob.scale = ((AP.fscale, AP.fscale, AP.fscale))
            
            bpy.context.scene.update()         
                                       
            # Additionally, for the renzograms we'll need to reposition the axis label
            # First get the first label, which should always exist (though for safety, if it doesn't then nothing will happen)
            xmax = None
            try:
                # Get one of the numerical labels to set the position
                scaleob = bpy.data.objects.get(str(reg.name.split('_RegionWire')[0]+'_RenzogramVelocityLabel_000'))
                # Set the position to be at the far right edge of the velocity numerical label plus a little bit more
                xmax = scaleob.location[0] + 1.1*scaleob.dimensions[0]               
 
                colourlabel = bpy.data.objects.get(str(reg.name.split('_RegionWire')[0]+'_RenzogramColourBarLabel'))
                colourlabel.location[0] = xmax
                
                # Let's also make the axis label be a bit bigger than the tick labels
                colourlabel.scale[0] = scaleob.scale[0]*1.5
                colourlabel.scale[1] = scaleob.scale[1]*1.5
                colourlabel.scale[2] = scaleob.scale[2]*1.5
                
                bpy.context.scene.update() 
            except:
                pass
                
bpy.context.scene.update() 