# For debugging purposes, create a list of the visibility and selectability status of every object in the file. This will let 
# us restore visibility to its actual state after enabling everything, as well as or instead of trying to ensure perfection.
# Based on GetRegVis.py, but much simpler since we just need everything in the entire file

# Script executed by : FRELLEDDeveloper.py

import bpy
import ast

obvislist = []

for ob in bpy.data.objects: 
    obvislist.append([ob.name, ob.hide, ob.hide_render, ob.hide_select])
    
# Store the list within the scene - see https://blender.stackexchange.com/questions/16511/how-can-i-store-and-retrieve-a-custom-list-in-a-blend-file
# Although supposedly possible to set as a list, easier just to convert to a string and convert back when necessary
bpy.data.scenes['3D']['FullObVisList'] = str(obvislist)
