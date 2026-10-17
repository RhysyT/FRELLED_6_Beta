# Store the current region visibilities in a list. Unlike GetRegVis.py, this one simply stores the visibilities of all regions
# and operates the same way regardless of viewing mode (2D or 3D).

# Script executed by : RenderRegionCameraButton.py

import bpy
import ast

# Get the current scene, i.e. viewing mode
oldscene = str(bpy.context.scene.name)

regvislist = []

for ob in bpy.data.objects: 
    if ob.name.endswith('_RegionWire') or ob.name.endswith('_RegionSolid'):
        regvislist.append([ob.name, ob.hide, ob.hide_render])
    
# Although possible to set as a list, easier just to convert to a string and convert back when necessary
bpy.data.scenes['3D']['RegListVis'] = str(regvislist)