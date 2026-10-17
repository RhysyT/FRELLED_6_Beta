# Clears the Find/Replace strings in the text editor properties side-panel. Designed to be run on startup only. 

# Script executed by : MainSetup.py

import bpy

# STANDARD CODE. Normally works, but not when calling from a script that runs on startup (maybe context is not fully
# initialised or something, though that seems strange).
#for area in bpy.context.screen.areas:
#    if area.type == 'TEXT_EDITOR':
#       bpy.context.space_data.find_text = ''
#       bpy.context.space_data.replace_text = ''


# CONTEXT OVERRIDE CODE. Adapated from the code in DisplaySetup for clearing Python console history, modified with ChatGPT.
# Change to the "Scripting" and "Scripting fast" screens to ensure it will definitely be visible, and reset strings in both
# text editors
screenames = ['Scripting', 'Scripting fast']
for screename in screenames :
    bpy.context.window.screen = bpy.data.screens[screename]

    for area in bpy.data.screens[screename].areas:
        if area.type == 'TEXT_EDITOR':
            override = bpy.context.copy()
            override['space_data'] = area.spaces.active
            override['region'] = area.regions[-1]
            override['area'] = area
            override['screen'] = bpy.context.screen

            # Set the find and replace operator properties
            override['space_data'].find_text = ''
            override['space_data'].replace_text = ''
            
# Change back to Scripting screen so the rest of the startup scripts can proceed
bpy.context.window.screen = bpy.data.screens['Scripting']

            
            
