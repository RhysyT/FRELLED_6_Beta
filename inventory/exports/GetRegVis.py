# Make a list of the region visibility in 3D mode. This will let us restore visibility correctly when switching back, rather 
# than having to reveal all regions (which would cause them all to have a hybrid display mode)
# A ridiculous idiosynchrosy of Blender is that although you can store lists in custom properties from the interactive console,
# this doesn't work when using scripts. So store them as strings instead, and use the ast module to convert them elsewhere.

# NOTE : The script is explicitly designed primarily for cataloguing. For example the user may create regions in 3D mode, then
# switch to 2D and create more, and then switch back. In this case it makes sense to have ALL regions, including the solid ones,
# visible. This is not so appropriate for other operations, where we may simply want to get the current visibility of all
# regions. For that, use GetRegVisLiteral.py.

# Script executed by : ShowFITSFunc.py; ViewModeButton.py

import bpy
import ast

# Get the current scene, i.e. viewing mode
oldscene = str(bpy.context.scene.name)

# In 3D mode, generate the list from scratch
if oldscene == '3D':
    regvislist = []

    for ob in bpy.data.objects: 
        if ob.name.endswith('_RegionWire') or ob.name.endswith('_RegionSolid'):
            regvislist.append([ob.name, ob.hide, ob.hide_render])
    
    #Store the list within the scene - see https://blender.stackexchange.com/questions/16511/how-can-i-store-and-retrieve-a-custom-list-in-a-blend-file
    #bpy.context.scene['RegListVis'] = regvislist
    # Although possible to set as a list, easier just to convert to a string and convert back when necessary
    bpy.data.scenes['3D']['RegListVis'] = str(regvislist)


# In 2D mode, append any regions not already in the list
if oldscene == '2D':
    regvislist = bpy.data.scenes['3D']['RegListVis']
    
    # Convert string to list
    regvislist = ast.literal_eval(bpy.data.scenes['3D']['RegListVis'])
    for ob in bpy.data.objects: 
        if ob.name.endswith('_RegionWire') or ob.name.endswith('_RegionSolid'):
            # Go through the whole region visibility list. If the object is not there, append it
            obinlist = False
            for i in range(len(regvislist)):
                if regvislist[i][0] == str(ob.name):
                    obinlist = True
            # When we need to append, it seems safest to ensure the object will be visible  
            if obinlist == False:
                regvislist.append([ob.name, False, False])
    
    # Convert the list back to a string and store it as internal property           
    bpy.data.scenes['3D']['RegListVis'] = str(regvislist)
