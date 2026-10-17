# Restore the saved visbility status of all objects

# Script executed by : FRELLEDDeveloper.py

import bpy
import ast

# Script imported as a function
import PopUpError
imp.reload(PopUpError)
from PopUpError import popup


# First check that the status list exists
if bpy.data.scenes['3D'].get('FullObVisList') is not None:
    obvislist = ast.literal_eval(bpy.data.scenes['3D']['FullObVisList'])
    for entry in obvislist:
        obj = bpy.data.objects[entry[0]]
        vis = entry[1]
        hdr = entry[2]
        obj.hide = vis
        obj.hide_render = hdr 
# If the status list does not exist, warn the user with a popup and explanation in the terminal
else:
    popup('Status list for setting visibility not found, see terminal', 'No status list found !')
    print('Restoring the visibility requires an existing list of visibilities. This is generated with the "Reveal all" or "Make all selectable" buttons.')
