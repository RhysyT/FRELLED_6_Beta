# Script to set the basic display properties needed for FRELLED.

# Script executed by : FRELLEDGUI.py

import bpy
import platform
import os

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

import bpy

# Simplify syntax
sysprefs = bpy.context.user_preferences.system
prefs = bpy.context.user_preferences

# Enable multi-sampling (OpenGL equivalent of OSA) for nice-looking figures. This requires the file be saved and re-opened
NeedToReOpen = False	
if sysprefs.multi_sample != '16':
    sysprefs.multi_sample = '16'
    NeedToReOpen = True

# Ensure that Auto Run Python Scripts is enabled
if sysprefs.use_scripts_auto_execute == False:
    sysprefs.use_scripts_auto_execute = True
    NeedToReOpen = True

# If either multi-sampling or ARPS was disabled, save the user preferences and re-open the file
# By doing this here, before the rest of the adjustments, any changes the user themselves has made to the theme are preserved	- only multi-sampling and ARPS are altered
if NeedToReOpen == True:  
    bpy.ops.wm.save_userpref()
    bpy.ops.wm.open_mainfile(filepath=bpy.data.filepath)


# Set background colour to be black (yes, this is a stupid syntax, but that's not my fault !)
prefs.themes['Default'].view_3d.space.gradients.high_gradient = ((0.0,0.0,0.0))

# Set border select background colour to be black
prefs.themes['Default'].view_3d.clipping_border_3d = ((0.0,0.0,0.0,0.0))

# Set wireframe colour to be white
prefs.themes['Default'].view_3d.wire = ((1.0,1.0,1.0))
prefs.themes['Default'].view_3d.wire_edit = ((1.0,1.0,1.0))

# Set nice colours for selected and active objects
prefs.themes['Default'].view_3d.object_selected = ((0.0, 0.6, 1.0))
prefs.themes['Default'].view_3d.object_active = ((0.0, 1.0, 1.0))

# Don't use the extremely annoying "cursor depth" thing which makes placing the cursor impossibly difficult
prefs.view.use_mouse_depth_cursor = False

# Disable grid floor and axes lines, maybe also possible to hide relationship lines
#https://blender.stackexchange.com/questions/126478/access-grid-of-3d-view-with-python
for thing in bpy.context.window.screen.areas:
    if thing.type == 'VIEW_3D':
        space = thing
            
space.spaces[0].show_floor = False
space.spaces[0].show_axis_x = False
space.spaces[0].show_axis_y = False
space.spaces[0].show_axis_z = False
space.spaces[0].grid_scale = 0.0

# Set textured display mode
space.spaces[0].viewport_shade = 'TEXTURED'

# Set clipping
space.spaces[0].clip_start = 0.01
space.spaces[0].clip_end = 5000.0


# Disable MipMaps
sysprefs.use_mipmaps = False
sysprefs.use_gpu_mipmap = False

# Set texture timeout to zero so won't be removed from GPU memory
sysprefs.texture_time_out = 0.0

# Set shading method to GLSL so textures will be displayed
for scn in bpy.data.scenes:
    scn.game_settings.material_mode = 'GLSL'
    
# Set the viewport shading to use textured mode. This is a daft syntax, but it works.
for thing in bpy.context.window.screen.areas:
    if thing.type == 'VIEW_3D':
        space = thing
        space.spaces[0].viewport_shade = 'TEXTURED'
        
# Clear the interactive console history, just to stop having hundreds of irrelavent commands in memory. Annoyingly, need to be
#  in the Scripting window for this to work, even though it should work from any screen
bpy.context.window.screen = bpy.data.screens['Scripting']

for area in bpy.data.screens['Scripting'].areas:
    if area.type == 'CONSOLE':
        override = bpy.context.copy()
        override['space_data'] = area.spaces.active
        override['region'] = area.regions[-1]
        override['area'] = area
        override['screen'] = bpy.context.screen 
        
bpy.ops.console.clear(override, scrollback=True, history=True) 

# Back to the screen we want
bpy.context.window.screen = bpy.data.screens['FRELLED']

# Clear the system console
thisos = platform.system()
if thisos == 'Windows':
    os.system('cls')
if thisos != 'Windows':
    os.system('clear')

# Emulate 3-button mouse (useful for Macs, and doesn't seem to cause any issues on Windows)
prefs.inputs.use_mouse_emulate_3_button = True

# Remove existing tabs from the tool shelf (FRELLEDDeveloper.py links to routines to restore them)
from bpy.utils import unregister_class

gpclasses = [c for c in dir(bpy.types) if c.startswith("VIEW3D_PT_tools")]

for c in gpclasses:
    cls = getattr(bpy.types, c)
    unregister_class(cls)
    
    
