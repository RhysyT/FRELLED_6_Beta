# Menu for optimising the display for creating figures. Allows the user to set the colours, toggle the grid, add axes and
# annotations to individual regions, and set up cameras.

# Script executed by : MainSetup.py

# CONTENTS
# 0 - PRELIMINARIES
# 1 - MAIN BUTTON OPERATIONS
# 2 - UPDATE FUNCTIONS
# 3 - DRAW THE GUI 
# 4 - CUSTOM PROPERTIES
# 5 - REGISTRATION
# 6 - EXECUTION AND ESSENTIAL NOTES



# PART ZERO - PRELIMINARY SETUP

import bpy
# These are needed for the file browswer button
from bpy_extras.io_utils import ImportHelper 
from bpy.types import Operator
from bpy.props import StringProperty
import os
import imp
import ast

import CheckCamera
imp.reload(CheckCamera)
from CheckCamera import checkcam

import CameraControl
imp.reload(CameraControl)
from CameraControl import cameratools

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

import ViewActiveCam
imp.reload(ViewActiveCam)
from ViewActiveCam import viewfromcamera

import HideAndReveal
imp.reload(HideAndReveal)
from HideAndReveal import showandtell

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername


# Get directory of Blender file
blenddir = bpy.path.abspath("//")

# Create subdirectory to hold the animation renders
if os.path.isdir('Movies') == False:
    os.mkdir('Movies')
    
# Set default rendering file path
bpy.context.scene.render.filepath = '//Movies/Animation.png'
    
    

# PART ONE : BUTTON OPERATIONS

# Help button for the main display options
class HelpFigureDisplayButton(bpy.types.Operator):
    bl_idname = 'helpfigdis.button'   # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Main Display Options.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Figures')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the annotations options
class HelpFigAnnotationsButton(bpy.types.Operator):
    bl_idname = 'helpfigann.button'   # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Region Annotations.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Figures')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the region management options
class HelpFigManagementButton(bpy.types.Operator):
    bl_idname = 'helpregmannann.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'            # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Region Management.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Figures')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}


# Help button for the basic figure options
class HelpCreateFiguresButton(bpy.types.Operator):
    bl_idname = 'helpcreatefigs.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'            # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Create Region Figures.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Figures')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    

# Help button for the camera control options
class HelpCameraControlButton(bpy.types.Operator):
    bl_idname = 'helpcamcontrol.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'            # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Camera Animation.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Figures')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}


# Help button for the FITS animation options
class HelpAnimateThingsButton(bpy.types.Operator):
    bl_idname = 'helpanimatethings.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'               # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Animate ALL THE THINGS.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Figures')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}         


# Operation for the display file selector button (the folder icon we use to open the file browser)
class PresetFileBrowserButton(Operator, ImportHelper):
    bl_idname = 'presetfilebrowser.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open file'              	  # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Name of the file to load or save preset display options' # Set the tooltip
    
    # Special filter property so the user will only see text files (they can manually disable this in the GUI)
    filter_glob = StringProperty(default='*.txt', options={'HIDDEN'})
 
    # What the button actually does
    def execute(self, context):
        # Make sure we're in the right directory
        os.chdir(blenddir)
        
        # Temporarily disable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False
        
        # Set the value stored in the GUI string - use only the filename
        bpy.data.scenes['Blender Data'].figures_props.preset_file = os.path.basename(self.filepath)
        # Use a global variable to hold the full path to the file. Not really necessary since we'll be working in this same 
		# directory anyway, but useful in general
        bpy.data.scenes['Blender Data'].figures_props.preset_fullfilename = self.filepath 
                
        # Re-enable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = True
    
        return {"FINISHED"}
    
    
# Save preset file button    
class SavePresetFileButton(bpy.types.Operator):
    bl_idname = 'save.presetfile'               # Name of operator
    bl_label = 'Save preset file'               # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Save all the display settings to a file' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['SaveFigureDisplay.py'].as_string())       
        return {"FINISHED"}
    
    
# Load preset file button    
class LoadPresetFileButton(bpy.types.Operator):
    bl_idname = 'load.presetfile'               # Name of operator
    bl_label = 'Load preset file'               # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Save all the display settings to a file' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['LoadFigureDisplay.py'].as_string())  
        return {"FINISHED"}
    
    
# Delete selected annotations button    
class DeleteAnnotationsButton(bpy.types.Operator):
    bl_idname = 'delete.annotations'               # Name of operator
    bl_label = 'Delete selected annotations'       # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Delete all selected annotations' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        FP = bpy.data.scenes['Blender Data'].figures_props
    
        selectedobjects = bpy.context.selected_objects
    
        for thisob in selectedobjects:
            for annlabel in ['_text', '_beam', '_circle', '_box', '_plus', '_cross', '_arrow', '_linebeam']:
                if annlabel in thisob.name:  
                    thisob.name = '*****'
                    bpy.context.scene.objects.unlink(thisob)      
        
        
        return {"FINISHED"}
    
    
# Add specified annotation button    
class AddAnnotationButton(bpy.types.Operator):
    bl_idname = 'add.annotation'               # Name of operator
    bl_label = 'Add specified annotations'     # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Add the chosen annotation for the selected region at the cursor location' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['AddAnnotationButton.py'].as_string())         
        return {"FINISHED"}
    

# Axes font selector
class FontFileBrowserButton(Operator, ImportHelper):
    bl_idname = 'fontfilebrowser.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open file'              	# Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Browse for TTF font files' # Set the tooltip
    
    # Special filter property so the user will only see text files (they can manually disable this in the GUI)
    filter_glob = StringProperty(default='*.ttf', options={'HIDDEN'})
 
    # What the button actually does
    def execute(self, context):
        # Make sure we're in the right directory
        os.chdir(blenddir)
        
        # Temporarily disable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False
        
        # Set the value stored in the GUI string - use only the filename
        bpy.data.scenes['Blender Data'].figures_props.font_file = os.path.basename(self.filepath)
        # Use a global variable to hold the full path to the file. Not really necessary since we'll be working in this same 
		# directory anyway, but useful in general
        bpy.data.scenes['Blender Data'].figures_props.font_fullfilename = self.filepath 
        
        # Set all text objects to use the new font. Fonts are technically a type of Blender curve :
        for curve in bpy.data.curves:
            # Presumably only text curves will have the font propert
            try:
                curve.font = bpy.data.fonts.load(bpy.data.scenes['Blender Data'].figures_props.font_fullfilename)
            except:
                pass
                      
        # Re-enable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = True
    
        return {"FINISHED"}


# Button to hide every region and its components apart from the selected ones
class HideAllOtherRegionsButton(bpy.types.Operator):
    bl_idname = 'hideothers.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Focus'                 # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Hide all unselected regions and their components' # Set the tooltip
 
    # What the button actually does
    def execute(self, context):
        # Call the hide and reveal script
        showandtell(hidestatus=True, invert=True, useall=False)
        
        return {"FINISHED"}
    

# Button to hide the currently selected region and its components
class HideThisRegionButton(bpy.types.Operator):
    bl_idname = 'hidethis.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Invert focus'        # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Hide the currently selected region and all its components' # Set the tooltip
 
    # What the button actually does
    def execute(self, context):
        # Call the hide and reveal script
        showandtell(hidestatus=True, invert=False, useall=False)
        
        return {"FINISHED"}    
    

# Button to reveal all regions and their components
class RevealAllRegionsButton(bpy.types.Operator):
    bl_idname = 'revealall.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Show everything'      # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Reveal all regions and their components' # Set the tooltip
 
    # What the button actually does
    def execute(self, context):
        # Call the hide and reveal script
        showandtell(hidestatus=False, invert=False, useall=True)
        
        return {"FINISHED"}     

    
# Two subroutines to create/enable active camera for a specified region or the whole cube, based on the toggle button.
# This first one uses the GUI values for all parameters shown in the Camera Animation Control panel, including the animation
# settings. The second one is very similar except that it sets camera properties to hardcoded defaults for easy figure setup,
# and does not create a camera based on the GUI properties (though the GUI can be used to update the camera once created).
class ActivateRegionCameraButton(bpy.types.Operator):
    bl_idname = 'activate.regcam'                # Name of operator
    bl_label = 'Add camera for region'           # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Setup the currently selected region (or whole cube) for making a nice figure and show a preview of the render. Rotate the view to escape the preview' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['ActivateRegionCameraButton.py'].as_string())          
        return {"FINISHED"}
    

# Second subroutine to create or retreive a region camera. This one uses default parameters to easily set up simple figures.
# Animation controls are not used.
class ActivateSimpleRegionCameraButton(bpy.types.Operator):
    bl_idname = 'activate.simpleregcam'          # Name of operator
    bl_label = 'Add camera for region'           # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Setup the currently selected region to make a simple 2D figure' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['ActivateSimpleRegionCameraButton.py'].as_string())         
        return {"FINISHED"}
    
    
# Delete cameras and their associated empties for the selected regions
class KillRegionCameraButton(bpy.types.Operator):
    bl_idname = 'kill.camera'           # Name of operator
    bl_label = 'Remove region cameras'  # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Deletes all existing cameras and associated empties from the selected regions. If no region selected and in Cube mode, removes the main cube camera' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['KillRegionCameraButton.py'].as_string())         
        return {"FINISHED"}


# Render the view from the active camera, automatically saving to the /Figures/ subdirectory
class RenderRegionCameraButton(bpy.types.Operator):
    bl_idname = 'render.regcam'                # Name of operator
    bl_label = 'Save figure'                   # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Render and save the image for the selected region. Images are stored in /Figures/' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        # First ensure the world colours are correct
        exec(bpy.data.texts['BackColourFunc.py'].as_string())
        # Now do the rendering   
        exec(bpy.data.texts['RenderRegionCameraButton.py'].as_string())       
        return {"FINISHED"}
    

# Render turntable rotation movie button    
class RenderTurntableButton(bpy.types.Operator):
    bl_idname = 'render.rotation'                    # Name of operator
    bl_label = 'Render turntable rotation animation' # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Render the animation. For a preview, use the playback controls at the bottom of the screen. Only animateds the camera and does not check which projections are needed - for more advanced controls, use the panel below' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        FP = bpy.data.scenes['Blender Data'].figures_props
        
        # "Keep UI" render mode so we don't display the image on screen while rendering
        bpy.context.scene.render.display_mode = 'NONE'
        
        # OpenGL rendering
        if FP.rendermode == 'opengl':
            # Use "invoke default" to ensure it doesn't render in the background, hence forcing the viewpoint to update correctly
            bpy.ops.render.opengl('INVOKE_DEFAULT', animation=True)
        
        # Standard Blender internal render engine    
        if FP.rendermode == 'full':
            bpy.ops.render.render('INVOKE_DEFAULT', animation=True)
            
        return {"FINISHED"}



# PART TWO - UPDATE FUNCTIONS

# Scale the camera's control empty and adjust the distance limits accordingly
def camscale_func(self, context):
    exec(bpy.data.texts['CamscaleFunc.py'].as_string())   	


# Choosing from preset screen and axes colours
def preset_func(self, context):
    FP = bpy.data.scenes['Blender Data'].figures_props
    # Option 1 : Screen colours - black background, white axes, white Blender labels. 
    # Note that setting the colour values calls the update functions automatically :
    # - FP.back_colour triggers backcolour_func (BackColourFunc.py)
    # - FP.axes_colour triggers axescol_func (self-contained)
    if FP.preset_menu == 'screen':
        FP.back_colour = [0.0,0.0,0.0]
        FP.axes_colour = [1.0,1.0,1.0]
        bpy.context.user_preferences.themes['Default'].view_3d.space.text_hi = [1.0,1.0,1.0]
    # Option 2 : Print colours - white background, black axes, black Blender labels.
    if FP.preset_menu == 'print':
        FP.back_colour = [1.0,1.0,1.0]  
        FP.axes_colour = [0.0,0.0,0.0]
        bpy.context.user_preferences.themes['Default'].view_3d.space.text_hi = [0.0,0.0,0.0]
        
    # Ensure the world data is actually applied to the current scene
    bpy.context.scene.world = bpy.data.worlds['World']
    

# Operation for the render file selector button (the folder icon we use to open the file browser)
class RenderFileBrowserButton(Operator, ImportHelper):
    bl_idname = 'renderfilebrowser.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open file'              	  # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Open file browser'       # Set the tooltip
    
    # Special filter property so the user will only see PNG files (they can manually disable this in the GUI)
    filter_glob = StringProperty(default='*.png', options={'HIDDEN'})
 
    # What the button actually does
    def execute(self, context):
        # Make sure we're in the right directory
        os.chdir(blenddir)
        
        # Temporarily disable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False
        
        # Set the value stored in the GUI string - use only the filename
        bpy.data.scenes['Blender Data'].figures_props.render_file = os.path.basename(self.filepath)
        # Use a global variable to hold the full path to the file. Not really necessary since we'll be working in this same 
		# directory anyway, but useful in general
        bpy.data.scenes['Blender Data'].figures_props.render_fullfilename = self.filepath 
        
        # Set the actual file path for rendering
        bpy.context.scene.render.filepath = bpy.data.scenes['Blender Data'].figures_props.render_fullfilename
                
        # Re-enable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = True
    
        return {"FINISHED"}
    

# Set start frame display file button    
class SetStartFrameButton(bpy.types.Operator):
    bl_idname = 'set.startframe'               # Name of operator
    bl_label = 'Set start frame'               # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Save all the current display settings to a file for the first frame in the sequence' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        FP = bpy.data.scenes['Blender Data'].figures_props
        
        # Set special check that we want to save the display file as the start file. This will allow the operator in the main
        # GUI script to save this with the correct name and location :
        FP.displayfiletype = 'Start'
        # Secondly we note down the start file frame for the interpolation script
        FP.start_frame = bpy.context.scene.frame_current
        
        # Now we call the operator from the other script
        bpy.ops.save.displayfile()
        
        # To prevent any conflicts with saving the diplay file manually (i.e. if the user now wants to save their own file,
        # reset the check
        FP.displayfiletype = 'None'
        # Note we should be able to use a true None here, not the string 'None' - Blender appears to have a bug
        
        return {"FINISHED"}


# Set end frame display file button    
class SetEndFrameButton(bpy.types.Operator):
    bl_idname = 'set.endframe'               # Name of operator
    bl_label = 'Set end frame'               # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Save all the current display settings to a file for the last frame in the sequence' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        FP = bpy.data.scenes['Blender Data'].figures_props
        
        # Set special check that we want to save the display file as the end file. This will allow the operator in the main 
        # GUI script to save this with the correct name and location :
        FP.displayfiletype = 'End'
        # Secondly we note down the start file frame for the interpolation script
        FP.end_frame = bpy.context.scene.frame_current
        
        # Now we call the operator from the other script
        bpy.ops.save.displayfile()
        
        # To prevent any conflicts with saving the diplay file manually (i.e. if the user now wants to save their own file,
        # reset the check
        FP.displayfiletype = 'None'
        
        return {"FINISHED"}
    

# Interpolate all the missing display files and enable animations. When the user re-opens the file, it will render according
# to the saved/interpolated display files   
class AnimateDisplayButton(bpy.types.Operator):
    bl_idname = 'animate.displaybutton'      # Name of operator
    bl_label = 'Animate display'             # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Interpolate the missing display files. Save this file first. To render the animation, save this file again and re-open. To prevent animation, see the AnimationControl.txt file in the AnimationDisplayFiles subdirectory' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['AnimateDisplayButton.py'].as_string())        
        return {"FINISHED"}


# Update background colour
def backcolour_func(self, context):
    exec(bpy.data.texts['BackColourFunc.py'].as_string())   


# Toggle display of grid
def togglegrid_func(self, context):
    for thing in bpy.context.window.screen.areas:
        if thing.type == 'VIEW_3D':
            space = thing
            
    if bpy.data.scenes['Blender Data'].figures_props.toggle_grid == True:
        space.spaces[0].show_floor = True
        space.spaces[0].show_axis_x = True
        space.spaces[0].show_axis_y = True
        space.spaces[0].show_axis_z = True
        space.spaces[0].grid_scale = 1.0
        
    if bpy.data.scenes['Blender Data'].figures_props.toggle_grid == False:
        space.spaces[0].show_floor = False
        space.spaces[0].show_axis_x = False
        space.spaces[0].show_axis_y = False
        space.spaces[0].show_axis_z = False
        space.spaces[0].grid_scale = 0.0 
        
        
# Change grid colour
def gridcol_func(self, context):
    bpy.context.user_preferences.themes['Default'].view_3d.grid = bpy.data.scenes['Blender Data'].figures_props.grid_colour


# Toggle ability to select region axes
def toggle_axes_select_func(self, context):
    exec(bpy.data.texts['ToggleAxesSelectFunc.py'].as_string())       
                
    
# Change axes colour
def axescol_func(self, context):
    # Change wireframe display directly
    bpy.context.user_preferences.themes['Default'].view_3d.wire = bpy.data.scenes['Blender Data'].figures_props.axes_colour
    
    # Also need to set the material colour of any labels and 2D axes
    axeswiremat = bpy.data.materials.get('AxesWire')
    axessoldmat = bpy.data.materials.get('AxesSolid')
    if axeswiremat is not None:
        axeswiremat.diffuse_color = bpy.data.scenes['Blender Data'].figures_props.axes_colour
    if axessoldmat is not None:
        axessoldmat.diffuse_color = bpy.data.scenes['Blender Data'].figures_props.axes_colour


# Update all camera properties. Calls the "enable" button function, but disables the parameter needed to switch to the camera
# view
def camprops_func(self, context):
    exec(bpy.data.texts['CamerapropsFunc.py'].as_string())
    
    
# Set start and end frames    
def frames_func(self, context):
    bpy.context.scene.frame_start = bpy.data.scenes['Blender Data'].figures_props.frame_start
    bpy.context.scene.frame_end = bpy.data.scenes['Blender Data'].figures_props.frame_end
    

# Allow the camera rotation or disable it (should really call this "enablecamrotate_func", but never mind)
def enablecam_func(self, context):
    FP = bpy.data.scenes['Blender Data'].figures_props
    
    # If rotation disabled, set rotation frames to 0. If enabled, no need to do anything (not really disabling the camera,
    # just resetting its animation)
    if FP.enable_camrotate == False:
        FP.frame_rotate = 0
    
    
# Animate the camera rotation. We only need to rotate the azimuth, which is set via the empty
def animatecam_func(self, context):
    exec(bpy.data.texts['AnimatecamFunc.py'].as_string())          


# Set rendered image resolution
def imageres_func(self, context):
    FP = bpy.data.scenes['Blender Data'].figures_props
    bpy.context.scene.render.resolution_x = FP.image_xpix
    bpy.context.scene.render.resolution_y = FP.image_ypix
    bpy.context.scene.render.resolution_percentage = 100
    
    
# Change colour of selected annotation objects
def setanncolour_func(self, context):
    exec(bpy.data.texts['SetAnnColFunc.py'].as_string()) 
                
                
# Change scaling of selected annotation objects
def setannscale_func(self, context):
    FP = bpy.data.scenes['Blender Data'].figures_props
    
    selectedobjects = bpy.context.selected_objects
    
    for thisob in selectedobjects:
        # Omits '_beam' and '_line' because these should be fixed by the FITS header
        for annlabel in ['_text', '_circle', '_box', '_plus', '_cross', '_arrow']:
            if annlabel in thisob.name:
                thisob.scale = [FP.annotation_scale, FP.annotation_scale, FP.annotation_scale]
                

# Show all or hide selected annotations
def toggleann_func(self, context):
    exec(bpy.data.texts['ToggleAnnFunc.py'].as_string())


# Set the current frame (can also use the timeline, but this is more convenient)
def currentframe_func(self, context):
    bpy.context.scene.frame_current = bpy.data.scenes['Blender Data'].figures_props.frame_current
    
    

# PART THREE - DRAW THE GUI

# Background and axes colour controls
class GlobalOptionsToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel30"                 # Not sure if needed
    bl_label = "Main display options"           # Labels the panel
    bl_space_type = "VIEW_3D"                   # Main area
    bl_region_type = "TOOLS"                    # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Figures"                # Label of the tool tab. If already exists, panel will be merged into that tab

	# Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        # First the file browser 
        # Add an extra label
        row = layout.row(align=False)
        row.label(text='Set global display options')
        row.operator("helpfigdis.button", icon='QUESTION', text='')

        col1 = layout.row(align=False)
        col1.label(text='Choose preset options :')
        col1.prop(bpy.data.scenes['Blender Data'].figures_props, 'preset_menu', text='')

        # Add the file loading button. First parameter refers to bl_idname in the the above Classes
        split=layout.split()
    
        row = split.row(align=True)
        row.operator('save.presetfile', text='Save')
        row.operator('load.presetfile', text='Load')
        
        row2 = split.row(align=True)
        
        row2.prop(bpy.data.scenes['Blender Data'].figures_props, 'preset_file')
        row2.operator("presetfilebrowser.button", icon='FILE_FOLDER', text='')
        
        split=layout.split()
        col1 = split.row(align=False)
        col1.label(text='Background :')
        col1.prop(bpy.data.scenes['Blender Data'].figures_props, 'back_colour')
              
        col2 = split.row(align=False)
        col2.prop(bpy.data.scenes['Blender Data'].figures_props, 'toggle_grid', toggle=True)
        col2.prop(bpy.data.scenes['Blender Data'].figures_props, 'grid_colour')
        
        split=layout.split()
        col1 = split.row(align=False)
        col1.label(text='Axes options :')
        col1.prop(bpy.data.scenes['Blender Data'].figures_props, 'toggle_axes_select', toggle=True)
        
        col2= split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].figures_props, 'axes_colour')
        
        col2.prop(bpy.data.scenes['Blender Data'].figures_props, 'font_file')
        col2.operator("fontfilebrowser.button", icon='FILE_FOLDER', text='')


# Annotation options
class RegionsToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel31"                 # Not sure if needed
    bl_label = "Region annotations"             # Labels the panel
    bl_space_type = "VIEW_3D"                   # Main area
    bl_region_type = "TOOLS"                    # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Figures"                # Label of the tool tab. If already exists, panel will be merged into that tab

	# Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        row = layout.row(align=False)
        row.label(text='Add labelling features for making shiny figures')
        row.operator("helpfigann.button", icon='QUESTION', text='')
        
        split=layout.split()
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].figures_props, 'annotation_menu', text='')
        
        col2 = split.row(align=False)
        col2.prop(bpy.data.scenes['Blender Data'].figures_props, 'annotation_colour')
        col2.prop(bpy.data.scenes['Blender Data'].figures_props, 'annotation_scale')
        
        split=layout.split()
        col3 = split.row(align=False)
        col3.prop(bpy.data.scenes['Blender Data'].figures_props, 'annotation_text')
        
        split=layout.split()
        col4 = split.row(align=False)
        col4.label(text='Operations :')
        col4.prop(bpy.data.scenes['Blender Data'].figures_props, 'toggle_annotations', toggle=True)
        col4.operator('delete.annotations', text='Delete')
        col4.operator('add.annotation', text='Add')


# Region/annotation visibility controls
class RegionsManagementShelf(bpy.types.Panel):    
    bl_idname = "panel.panel32"                # Not sure if needed
    bl_label = "Region/figure management"      # Labels the panel
    bl_space_type = "VIEW_3D"                  # Main area
    bl_region_type = "TOOLS"                   # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Figures"               # Label of the tool tab. If already exists, panel will be merged into that tab

	# Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        row = layout.row(align=False)
        row.label(text='Control which regions and their components are visible')
        row.operator("helpregmannann.button", icon='QUESTION', text='')
        
        split=layout.split()
        col1 = split.row(align=False)
        col1.operator('hideothers.button', text='Focus on selected')
        col1.operator('hidethis.button', text='Hide this one')
        col1.operator('revealall.button', text='Reveal everything')



# Set up figures for selected region or whole cube (automatically face on, requires limited user input)
class RegionCameraToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel33"                 # Not sure if needed
    bl_label = "Create region figures"          # Labels the panel
    bl_space_type = "VIEW_3D"                   # Main area
    bl_region_type = "TOOLS"                    # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Figures"                # Label of the tool tab. If already exists, panel will be merged into that tab

	# Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        row = layout.row(align=False)
        row.label(text='Set up and save a figure of the selected region')
        row.operator("helpcreatefigs.button", icon='QUESTION', text='')
        
        split=layout.split()
        col1 = split.row(align=False)
        col1.operator('kill.camera', text='Clear camera')
        col1.operator('activate.simpleregcam', text='Image edit')
        
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].figures_props, 'cam_fov')
        
        split=layout.split()
        col3 = split.row(align=True)
        col3.prop(bpy.data.scenes['Blender Data'].figures_props, 'image_xpix')
        col3.prop(bpy.data.scenes['Blender Data'].figures_props, 'image_ypix')
        
        col4 = split.row(align=False)
        col4.prop(bpy.data.scenes['Blender Data'].figures_props, 'toggle_OSA', toggle=True)
        col4.operator('render.regcam', text='Save image')
        
                
# Set up turntable animations for the selected region or the whole cube
class TurntableToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel34"                 # Not sure if needed
    bl_label = "Camera animation control"       # Labels the panel
    bl_space_type = "VIEW_3D"                   # Main area
    bl_region_type = "TOOLS"                    # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Figures"                # Label of the tool tab. If already exists, panel will be merged into that tab

	# Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        row = layout.row(align=False)
        row.label(text='Create rotation animations and advanced camera operations')
        row.operator("helpcamcontrol.button", icon='QUESTION', text='')

        split=layout.split()
        
        col1 = split.row(align=False)
        col1.operator('activate.regcam', text='Enable')
        
        # Use whole cube or single region. The 'expand=True' displays it as a toggle button instead of a dropdown menu
        col1.prop(bpy.data.scenes['Blender Data'].figures_props, 'camtarget', expand=True)
        
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].figures_props, 'render_file')
        col2.operator("renderfilebrowser.button", icon='FILE_FOLDER', text='')
        
        split=layout.split()
        split.label(text='Camera rotation and target position')
        split=layout.split()
        col3 = split.row(align=True)
        col3.prop(bpy.data.scenes['Blender Data'].figures_props, 'cam_alt')        
        col3.prop(bpy.data.scenes['Blender Data'].figures_props, 'cam_az')
        
        col4 = split.row(align=True)
        col4.prop(bpy.data.scenes['Blender Data'].figures_props, 'target_shiftx')
        col4.prop(bpy.data.scenes['Blender Data'].figures_props, 'target_shifty') 
        col4.prop(bpy.data.scenes['Blender Data'].figures_props, 'target_shiftz')
        
        split=layout.split()
        col5 = split.row(align=True)
        col5.prop(bpy.data.scenes['Blender Data'].figures_props, 'cammode', expand=True)
        
        col6 = split.row(align=True)
        col6.prop(bpy.data.scenes['Blender Data'].figures_props, 'regcam_scale')
        col6.prop(bpy.data.scenes['Blender Data'].figures_props, 'cam_fov')
        
        split=layout.split()
        col7 = split.row(align=True)
        col7.prop(bpy.data.scenes['Blender Data'].figures_props, 'image_xpix')
        col7.prop(bpy.data.scenes['Blender Data'].figures_props, 'image_ypix')
        
        col8 = split.row(align=True)
        col8.prop(bpy.data.scenes['Blender Data'].figures_props, 'rendermode', expand=True)
        
        split=layout.split()
        split.label(text='Frame control')
        split=layout.split()
        col9= split.row(align=True)
        
        col9.prop(bpy.data.scenes['Blender Data'].figures_props, 'frame_start')
        col9.prop(bpy.data.scenes['Blender Data'].figures_props, 'frame_end')
        col9.prop(bpy.data.scenes['Blender Data'].figures_props, 'frame_rotate')
        
        col10= split.row(align=True)
        col10.operator('render.rotation', text='Render camera animation')


# Enable animations of all interpolatable parameters
class AnimateAllTheThingsShelf(bpy.types.Panel):    
    bl_idname = "panel.panel35"                 # Not sure if needed
    bl_label = "Animate ALL THE THINGS !"       # Labels the panel
    bl_space_type = "VIEW_3D"                   # Main area
    bl_region_type = "TOOLS"                    # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Figures"                # Label of the tool tab. If already exists, panel will be merged into that tab

	# Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        row = layout.row(align=False)
        row.label(text='Set up animations of all the available display parameters')
        row.operator("helpanimatethings.button", icon='QUESTION', text='')
        
        
        split=layout.split()
        col1 = split.column(align=True)
        col1.label(text='Use the frame slider to choose the start frame, set all the display') 
        col1.label(text='values, repeat for the end frame, then render the animation.')
        
        split=layout.split()
        
        col1 = split.row(align=False)
        
        col1.prop(bpy.data.scenes['Blender Data'].figures_props, 'animate_fits')
        col1.prop(bpy.data.scenes['Blender Data'].figures_props, 'enable_camrotate')
        col1.prop(bpy.data.scenes['Blender Data'].figures_props, 'frame_current') 
        
        split=layout.split()
        col2 = split.row(align=False)
        col2.operator('set.startframe', text='Set start display')
        col2.operator('set.endframe', text='Set end display')
        col2.operator('animate.displaybutton', text='Prepare animation')        
    


# PART FOUR - DEFINE CUSTOM PROPERTIES

# Define the properties for our custom buttons and parameters. Will be assigned the prefix figures_props, see the register 
# subroutine below
class FiguresPropertyGroup(bpy.types.PropertyGroup):
    # Menu to choose some standard preset options
	# Syntax : property name, GUI label, GUI tooltip description
    preset_menu = bpy.props.EnumProperty(items=[('screen', 'Screen', 'Standard screen options : black background, white axes. Good for screens, poor for printing'), ('print', 'Print', 'Standard print options : white background, black axes. Lower contrast but better for printouts')], name='Preset colours', default='screen', description='Preset display options ', update=preset_func)
    
    preset_file = bpy.props.StringProperty(name='', default='FiguresDefaultFile.txt', description='File containing the major parameters used in this tab')
    # The GUI shows only the filename. The full file name includes the directory (not shown anywhere in the GUI)
    preset_fullfilename = bpy.props.StringProperty(name='')
    
    
    # Background colour picker
    back_colour = bpy.props.FloatVectorProperty(name='', subtype='COLOR',default=(0.0,0.0,0.0),soft_min=0.0,soft_max=1.0,description='Click to choose the colour of the background', update=backcolour_func)
   
    # Toggle grid on or off
    toggle_grid = bpy.props.BoolProperty(name='Grid', default=False, description='Show the background grid', update=togglegrid_func)
    
    # Grid colour picker
    grid_colour = bpy.props.FloatVectorProperty(name='',subtype='COLOR',default=(0.0,0.0,0.0),soft_min=0.0,soft_max=1.0,description='Click to choose the colour of the grid lines, if enabled', update=gridcol_func)


    # Axes font file browser
    font_file = bpy.props.StringProperty(name='', default='Blender internal font', description='Choose a font for all text objects, including the axes. Applies only to existing text')
    font_fullfilename = bpy.props.StringProperty(name='')
    
    # Enable axes selection
    toggle_axes_select = bpy.props.BoolProperty(name='Selectable', default=False, description='If enabled, the user can select the region axes for fine-tuning their size/position or editing the text. NOTE : the region itself must be selected for this to work correctly, especially when deactivating !', update=toggle_axes_select_func)

    # Axes colour picker
    axes_colour = bpy.props.FloatVectorProperty(name='',subtype='COLOR',default=(1.0,1.0,1.0),soft_min=0.0,soft_max=1.0,description='Click to choose the colour of the axes labels and lines', update=axescol_func)


    # Annotation menu
    annotation_menu = bpy.props.EnumProperty(items=[('text', 'Text', 'Add text entered in the box below'), ('beam', 'Beam', 'Add an ellipse of the same size as the beam, based on the FITS header'), ('linebeam', 'Beam line', 'Add a line of the same major axis as the beam, based on the FITS header'), ('circle', 'Circle/torus', 'Useful for nuclear fusion and delcious tasy dougnuts. Not to be confused with Taurus, which is for astrology. Looks like a cirlce from the front'), ('box', 'Box', 'An open box of the size specified'), ('cross', 'Cross', 'Nothing to do with Jesus'), ('plus', 'Plus', 'Standard plus sign +'), ('arrow', 'Arrow', 'For pointing at things')], default='text', name='Annotation type', description='Choose an annotation object to add')

    # Annotation colour
    annotation_colour = bpy.props.FloatVectorProperty(name='',subtype='COLOR',default=(0.0,1.0,0.0),soft_min=0.0,soft_max=1.0,description='Click to choose the colour of the new or selected annotation feature', update=setanncolour_func)
   
    # Annotation scale float slider
    annotation_scale = bpy.props.FloatProperty(name='Scale', min=0.0, max=100.0, default=1.0, description='Scale of the selected or new annotation', update=setannscale_func)

    # Text when adding a label
    annotation_text = bpy.props.StringProperty(name='', default='Space Monkeys !', description='Text when adding a new label. To edit existing text, select it and use TAB to enter edit mode in the 3D view')

    # Toggle annotation visibility (let it hide selected when activated, and reveal all when deactivated)
    toggle_annotations = bpy.props.BoolProperty(name='Hide', default=False, description='Hides the selected annotations when activated. Deactivation reveals all hidden annotations', update=toggleann_func)


    # Distance of the camera from the control empties
    regcam_scale = bpy.props.FloatProperty(name='Dist', min=0.0, max=10000.0, default=1.0, description='Scale the distance of the camera from its target viewpoint', update=camscale_func)


    # Image X size in pixels
    image_xpix = bpy.props.IntProperty(name='Xpx', soft_min=0, soft_max=4000, default=1000, step=1, description='Horizontal image size in pixels', update=imageres_func)
    
    # Image Y size in pixels
    image_ypix = bpy.props.IntProperty(name='Ypx', soft_min=0, soft_max=4000, default=1000, step=1, description='Vertical image size in pixels', update=imageres_func)

    # Toggle OSA
    toggle_OSA = bpy.props.BoolProperty(name='OSA', default=False, description='Use oversampling. Better quality image but very slow if the FITS file is visible')

    
    # Rendered images for turntable animations
    render_file = bpy.props.StringProperty(name='', default='Rotation.png', description='Filename prefix for animation images. Full name will be of the format Render_001.png, Render_002.png, etc.')
    # The GUI shows only the filename. The full file name includes the directory (not shown anywhere in the GUI)
    render_fullfilename = bpy.props.StringProperty(name='', default='//Movies/Animation.png')
    
    # Toggle to select whether camera setup applies to selected region or the whole cube (same setup as for dropdown menus,
    # but use "expand=True" when drawing the GUI to make it a toggle
    camtarget = bpy.props.EnumProperty(items=[('cube', 'Cube', 'Set up camera to show whole data set. When saving the image, annotations and maps for ALL regions will be visible, unless otherwise hidden'),('region', 'Region', 'Set up camera to look at a particular region. When saving the image, only annotations and maps for the selected regions will be visible')],default='region', name='Camera target', description='Choose whether the camera should point at the centre of the whole data set or the selected region')

    # Camera altitude in degrees
    cam_alt = bpy.props.FloatProperty(name='Alt', min=-90.0, max=90.0, default=0.0, step=1.0, description='Altitude (vertical rotation) of the camera', update=camprops_func)
    
    # Camera azimuth in degrees
    cam_az  = bpy.props.FloatProperty(name='Az', min=0.0, max=360.0, default=0.0, step=1.0, description='Azimuth (horizontal rotation) of the camera. Note this is ignored if a rotation animation is enabled', update=camprops_func)

    # Camera viewing target shift from centre in Blender units
    target_shiftx = bpy.props.FloatProperty(name='', soft_min=-1000.0, soft_max=1000.0, default=0.0, step=1, description='Shift of camera target along the x-axis, in pixels', update=camprops_func)
    target_shifty = bpy.props.FloatProperty(name='', soft_min=-1000.0, soft_max=1000.0, default=0.0, step=1, description='Shift of camera target along the y-axis, in pixels', update=camprops_func)
    target_shiftz = bpy.props.FloatProperty(name='', soft_min=-1000.0, soft_max=1000.0, default=0.0, step=1, description='Shift of camera target along the z-axis, in pixels', update=camprops_func)

    # Whether the camera should be orthographic or use perspective
    cammode = bpy.props.EnumProperty(items=[('ortho', 'Orthographic', 'Render without perspective. Image field of view will be in pixels'),('persp', 'Perspective', 'Render using perspective. Image field of view will be in degrees')],default='ortho', name='Camera mode', description='Choose whether to render with or without perspective. When switching to perspective mode, change the FOV to < 180 or the view will be upside-down !', update=camprops_func)

    # Image scale (Blender units (pixels) in orthographic mode, degrees in perspective mode
    cam_fov  = bpy.props.FloatProperty(name='FOV', min=0.0, soft_max=1000.0, default=0.0, step=1.0, description='Field of view. Units are pixels (orthographic mode) or degrees (perspective mode). In ortho mode, use 0 to set the FOV to the size of the region. In persepctive mode, will give upside-down camera if > 180.', update=camprops_func)


    # Rendering mode : OpenGL or full render. By having the update function the same as updating the background colour
    # function, this ensure the world colours are always the same as the background colours
    rendermode = bpy.props.EnumProperty(items=[('opengl', 'OpenGL', 'Fast as-shown quality render of the screen using OpenGL'),('full', 'Full render', 'Render image using Blender internal engine. Higher quality than OpenGL but much slower')],default='opengl', name='Camera mode', description='Choose whether to render in OpenGL mode (fast) or using Blender internal render engine (slow, but better quality)', update=backcolour_func)

    # Frames to render / number used for one complete rotation
    frame_start  = bpy.props.IntProperty(name='', min=1, soft_max=1000, default=1, step=1, description='Start fame to render', update=frames_func)
    frame_end    = bpy.props.IntProperty(name='', min=1, soft_max=1000, default=250, step=1, description='End frame to render', update=frames_func)
    frame_rotate = bpy.props.IntProperty(name='', min=0, soft_max=1000, default=250, step=1, description='Sets the number of frames for a complete camera rotation (turntable stye), or 0 to keep the camera static', update=animatecam_func)


    # More advanced animation options
    animate_fits = bpy.props.BoolProperty(name='Animate FITS', description='Also animate the FITS files used in each frame. Requires a consistent naming syntax : no underscore except for the suffix "_NNN" to indicate the frame number')
    enable_camrotate = bpy.props.BoolProperty(name='Animate camera', default=True, description='Use the camera rotation', update=enablecam_func)
    frame_current = bpy.props.IntProperty(name='Frame', min=1, soft_max=1000, default=1, step=1, description='Choose the current frame (can also use the timeline at the bottom of the window)', update=currentframe_func)

    # Check for the diplay file operator that we might be using the start or end frame rather than a user-specified version
    displayfiletype = bpy.props.StringProperty(name='', default='None', description='')
    # Start frame value for the interpolation script (in case multiple display files are found in the AnimationDisplayFiles
    # subdirectory)
    start_frame = bpy.props.IntProperty(name='', min=1, soft_max=1000, default=1, step=1, description='')
    # Similarly, end frame value for the interpolation script
    end_frame = bpy.props.IntProperty(name='', min=1, soft_max=1000, default=250, step=1, description='')    
    

    # Non-GUI parameter for controlling whether the "enable" button should switch to the camera view or not (since the button
    # is also called as an update function to the camera parameters)
    enableview = bpy.props.BoolProperty(name='', default=True, description='')
    
    # Non-GUI parameter to set if any of the camera property GUI values trigger an update to the actual values or not. Useful
    # since when we just want to switch to an existing camera view, we'll want to update the GUI without also updating the
    # camera property values themsleves (prevents recursion)
    updatecam = bpy.props.BoolProperty(name='', description='', default=True)
    
    # Non-GUI parameter to set if we want to animate the isosurfaces or not
    doisos = bpy.props.BoolProperty(name='', description='', default=False)


    
# PART FIVE - REGISTRATION

# Register the panels and properties so they can be used        
def register():
    bpy.utils.register_class(FiguresPropertyGroup)
    # Enable the figures property group class in the scene context
    bpy.types.Scene.figures_props = bpy.props.PointerProperty(type=FiguresPropertyGroup)
    bpy.utils.register_class(HelpFigureDisplayButton)
    bpy.utils.register_class(HelpFigAnnotationsButton)
    bpy.utils.register_class(HelpFigManagementButton)
    bpy.utils.register_class(HelpCreateFiguresButton)
    bpy.utils.register_class(HelpCameraControlButton)
    bpy.utils.register_class(HelpAnimateThingsButton)
    bpy.utils.register_class(GlobalOptionsToolShelf)
    bpy.utils.register_class(PresetFileBrowserButton)
    bpy.utils.register_class(SavePresetFileButton)
    bpy.utils.register_class(LoadPresetFileButton)
    bpy.utils.register_class(FontFileBrowserButton)
    bpy.utils.register_class(RegionsToolShelf)
    bpy.utils.register_class(RegionsManagementShelf)
    bpy.utils.register_class(HideAllOtherRegionsButton)
    bpy.utils.register_class(HideThisRegionButton)
    bpy.utils.register_class(RevealAllRegionsButton)
    bpy.utils.register_class(DeleteAnnotationsButton)
    bpy.utils.register_class(AddAnnotationButton)
    bpy.utils.register_class(ActivateRegionCameraButton)
    bpy.utils.register_class(ActivateSimpleRegionCameraButton)
    bpy.utils.register_class(KillRegionCameraButton)
    bpy.utils.register_class(RenderRegionCameraButton)
    bpy.utils.register_class(RegionCameraToolShelf)
    bpy.utils.register_class(RenderFileBrowserButton)
    bpy.utils.register_class(TurntableToolShelf)
    bpy.utils.register_class(RenderTurntableButton)
    bpy.utils.register_class(SetStartFrameButton)
    bpy.utils.register_class(SetEndFrameButton)
    bpy.utils.register_class(AnimateDisplayButton)
    bpy.utils.register_class(AnimateAllTheThingsShelf)
    

# If we want to disable the script we need to unregister stuff
def unregister():
    # Delete the custom property pointer
    del bpy.types.Scene.figures_props 
    # Now we can continue to unregister classes normally
    bpy.utils.unregister_class(HelpFigureDisplayButton)
    bpy.utils.unregister_class(HelpFigAnnotationsButton)
    bpy.utils.unregister_class(HelpFigManagementButton)
    bpy.utils.unregister_class(HelpCreateFiguresButton)
    bpy.utils.unregister_class(HelpCameraControlButton)
    bpy.utils.unregister_class(HelpAnimateThingsButton)
    bpy.utils.unregister_class(GlobalOptionsToolShelf)
    bpy.utils.unregister_class(PresetFileBrowserButton)
    bpy.utils.unregister_class(LoadPresetFileButton)
    bpy.utils.unregister_class(FontFileBrowserButton)
    bpy.utils.unregister_class(RegionsToolShelf)
    bpy.utils.unregister_class(RegionsManagementShelf)
    bpy.utils.unregister_class(DeleteAnnotationsButton)
    bpy.utils.unregister_class(AddAnnotationButton)
    bpy.utils.unregister_class(ActivateRegionCameraButton)
    bpy.utils.unregister_class(ActivateSimpleRegionCameraButton)
    bpy.utils.unregister_class(KillRegionCameraButton)
    bpy.utils.unregister_class(RenderRegionCameraButton)
    bpy.utils.unregister_class(RegionCameraToolShelf)
    bpy.utils.unregister_class(PresetFileBrowserButton)
    bpy.utils.unregister_class(TurntableToolShelf)
    bpy.utils.unregister_class(RenderTurntableButton)
    bpy.utils.unregister_class(SetStartFrameButton)
    bpy.utils.unregister_class(SetEndFrameButton)
    bpy.utils.unregister_class(AnimateDisplayButton)    
    bpy.utils.unregister_class(AnimateAllTheThingsShelf)



# PART SIX - EXECUTION AND ESSENTIAL NOTES
# Main code to run the script
# See the FRELLEDGUI.py script for a more conventional way to call the code
register()