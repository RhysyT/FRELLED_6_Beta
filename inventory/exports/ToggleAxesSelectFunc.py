# Toggle whether the region axes can be selected or not

# Script executed by : FRELLEDFigures.py

import bpy

# Simplify syntax
FP = bpy.data.scenes['Blender Data'].figures_props

# Get list of selected regions
reglist = selectedregions()   

# Prefix varies from region to region
for ob in reglist:
    regname = ob.name.split('Region')[0]  # Will give us a trailing _    
    mapname = bpy.data.scenes['Blender Data'].custom_props.viewmode+regname+'RegionWireAxes'

    for ob in bpy.data.objects:              
        if mapname in ob.name:
            # Make the objects unselectable (and also unselect them, just to be sure)
            if FP.toggle_axes_select == False: 
                selectionstate = ob.select
                ob.select = False
                ob.hide_select = True
            
            # Make the objects selectable (no need to actually select them)    
            if FP.toggle_axes_select == True: 
                ob.hide_select = False    