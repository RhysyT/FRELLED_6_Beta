# Checks if the selected object is of a map type requiring transparency, and if so, enables it depending on the GUI settings

# Script executed by : FRELLEDAnalysis.py; GenerateRegionMapButton.py

import bpy

# List of names of maps to check for
obnames = ['_FluxMap', '_VelocityMap', '_RGB', '_VelDispMap']
# Maybe handle '_isosurf' separately

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Avoid bug in Blender where we can't just use bpy.context.selected_objects. Only operate on selected maps
for ob in bpy.data.objects: 
    if ob.select == True:
        # Check to see if the object is one of the maps that need to account for transparency
        for objname in obnames:
            if objname in ob.name:
                # Material (and texture) name should be the same as the object name
                mat = bpy.data.materials[ob.name]

                # User wants transparency :
                if AP.mapopacity == 'transparent':
                    print('Enabling transparency',ob.name)
                    bpy.data.textures[ob.name].use_alpha = False
                    mat.texture_slots[0].use_map_alpha = True
                
                # User wants things to be opaque :
                if AP.mapopacity == 'opaque':
                    bpy.data.textures[ob.name].use_alpha = False
                    mat.texture_slots[0].use_map_alpha = False