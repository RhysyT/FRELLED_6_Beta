# Toggle between orthographic and perspective viewing modes

# Script executed by : FRELLEDAnalysis.py

import bpy

# To use the view3d operator, we must define the context very rigorously
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        viewingarea = area
        break               # For some reason it must be the first appropriate area so stop the for loop here

for region in area.regions:
    if region.type == "WINDOW":
        viewingregion = region
        break

space = viewingarea.spaces[0]

viewcontext = bpy.context.copy()
viewcontext['area'] = viewingarea
viewcontext['region'] = viewingregion
viewcontext['space_data'] = space
    
# Finally we can actually use the operator to alter the view
bpy.ops.view3d.view_persportho()