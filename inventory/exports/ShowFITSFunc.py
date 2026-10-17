# Toggles the display of the FITS file, also setting region visibility if switching between 3D and 2D modes

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal script imported as a function
import GetRegList
imp.reload(GetRegList) 
from GetRegList import getallregions

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props

# Call the GetRegVis script. This creates and stores a list of the visibility of all regions so we can restore them later
exec(bpy.data.texts['GetRegVis.py'].as_string())
        
# Extra functionality only needed in 2D mode
if bpy.context.scene.name == '2D':
    # Get a list of all regions
    regions = getallregions() 
    
    # First, we need to disable the auto-hide script (AnimateMaskVisibility.py) so that regions will be visible when the data
    # view is disabled
    if AP.show_fits == False:
        CP.auto_hide = False
    
    # And conversely we must ensure the masks are automatically hidden when the FITS data is visible...
    if AP.show_fits == True:
        CP.auto_hide = True
        
    # Second, disabling the auto-hide script won't make regions visible automatically. We need to do this manually :
    if AP.show_fits == False:
        for thisreg in regions:
            thisreg.hide = False
            thisreg.hide_render = False
            
    # And the converse : regions must be visible (by default) if the FITS file is visible
    if AP.show_fits == True:
        for thisreg in regions:
            thisreg.hide = False
            thisreg.hide_render = False  