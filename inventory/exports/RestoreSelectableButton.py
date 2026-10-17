# Restore the selectability of all objects in the scene, from a stored list

# Script executed by : FRELLEDDeveloper.py

import bpy
import ast

# Script imported as function
import PopUpError
imp.reload(PopUpError)
from PopUpError import popup

print('Running restore selectability...')      
# First check that the status list exists
if bpy.data.scenes['3D'].get('FullObVisList') is not None:
    print('Found list !')
    obvislist = ast.literal_eval(bpy.data.scenes['3D']['FullObVisList'])
    
    for entry in obvislist:
        obj = bpy.data.objects[entry[0]]
        sel = entry[3]
        # Remember sel == hide_select, so if it's True then the object is supposed to be hidden
        if sel == True and obj.select == True:
            print('Deselecting',obj.name)
            obj.select = False
        obj.hide_select = sel
# If the status list does not exist, warn the user with a popup and explanation in the terminal
else:
    popup('Status list for setting selectablility not found, see terminal', 'No status list found !')
    print('Restoring the selectability requires an existing list of selectabilities. This is generated with the "Reveal all" or "Make all selectable" buttons.')

# Remove active objects. If the user selected and object and now it's unselectable, having the active object as an unselectable
# object would be confusing !
bpy.context.scene.objects.active = None