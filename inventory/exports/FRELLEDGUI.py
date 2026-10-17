# Main display menu tab

# Script executed by : MainSetup.py

# CONTENTS
# 0 - PRELIMINARIES
# 1 - MAIN BUTTON OPERATIONS
# 2 - UPDATE FUNCTIONS
# 3 - CUSTOM PROPERTIES
# 4 - DRAW THE GUI
# 5 - REGISTRATION
# 6 - EXECUTION AND ESSENTIAL NOTES


# PART ZERO - PRELIMNARY SETUP
import bpy
# These are needed for the file browswer button
from bpy_extras.io_utils import ImportHelper 
from bpy.types import Operator
from bpy.props import StringProperty
import os
import sys
import subprocess
import platform
import warnings
import time
import imp
import re

# Internal scripts imported as functions
import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import PopUpError
imp.reload(PopUpError)
from PopUpError import popup

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import CheckHeightPlanes
imp.reload(CheckHeightPlanes)
from CheckHeightPlanes import checkheightsource

import CheckHeightObjects
imp.reload(CheckHeightObjects)
from CheckHeightObjects import checkheightobs

import CreateHeightObjects
imp.reload(CreateHeightObjects)
from CreateHeightObjects import createheightobs

# Suppress the stupid message about DAG zero
warnings.filterwarnings("ignore", message="DAG zero")

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

# We need to know the command to start Blender's version of Python, which depends on the OS
bpydir = sys.exec_prefix
thisos = platform.system()
if thisos == 'Windows':
    thispy = bpydir+"\\bin\\python.exe"
# Linux and Mac are different :
if thisos == 'Linux' or thisos == 'Darwin':
    thispy = bpydir+"/bin/python3.5m"



# PART ONE - MAIN BUTTONS AND THEIR FUNCTIONALITY

# Help button for the Files section
class HelpFileBrowserButton(bpy.types.Operator):
    bl_idname = 'helpfiles.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Main Display Settings.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'GUIAndGeneral')
        helpfile = os.path.join(helpdir, helpfilename)
                
        # OS-independent way to open a text file   
        webbrowser.open('file://'+helpfile)

        
        return {"FINISHED"}


# Help button for the Loading section
class HelpLoadingButton(bpy.types.Operator):
    bl_idname = 'helpload.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'      # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Load And Display.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'GUIAndGeneral')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the Advanced Files section
class HelpAdvancedFilesButton(bpy.types.Operator):
    bl_idname = 'helpadvancedfiles.button'  # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'             # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Advanced File Options.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'GUIAndGeneral')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the Velocity map section
class HelpVelocityMapButton(bpy.types.Operator):
    bl_idname = 'helpvelocity.button' # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Velocity Maps.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'GUIAndGeneral')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the multi-volume section
class HelpMultiVolumeButton(bpy.types.Operator):
    bl_idname = 'helpmulti.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Multi-Volume Settings.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'GUIAndGeneral')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the advanced display section
class HelpAdvancedDisplayButton(bpy.types.Operator):
    bl_idname = 'helpadvdisp.button'  # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Advanced Display Options.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'GUIAndGeneral')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}


# Help button for the heightfield section
class HelpHeightButton(bpy.types.Operator):
    bl_idname = 'helpheight.button'   # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Heightfield Display.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'GUIAndGeneral')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
        

# Operation for the file selector button (the folder icon we use to open the file browser)
class FileBrowserButton(Operator, ImportHelper):
    bl_idname = 'filebrowser.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open file'              # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Browse for FITS files' # Set the tooltip
    
    # Special filter property so the user will only see FITS files (they can manually disable this in the GUI)
    filter_glob = StringProperty(default='*.fits;*.FITS;*.fit;*.FIT', options={'HIDDEN'})
 
    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        CP = bpy.data.scenes['Blender Data'].custom_props
        AP = bpy.data.scenes['Blender Data'].analysis_props
        
        # Make sure we're in the right directory
        os.chdir(blenddir)
        
        # Temporarily disable the modal views script
        CP.use_modal_views = False
        
        # Set the value stored in the GUI string - use only the filename
        CP.fits_file = os.path.basename(self.filepath)
        # Use a global variable to hold the full path to the file. Not really necessary since we'll be working in this same 
        # directory anyway, but useful in general
        CP.fullfilename = self.filepath 
        
        # Also set the file used in the Analysis script. The user can change that one separately if they need to.
        AP.analysis_fits_file = CP.fits_file #os.path.basename(self.filepath)
        AP.analysis_fullfilename = CP.fullfilename #self.filepath 
        
        # Set the filecheck to be the Main file and run the fixing script. This checks for excessive HISTORY keywords in the
        # FITS header and 4-axes arrays, warning the users to use a correction script if necessary
        CP.filecheck = 'Main'
        exec(bpy.data.texts['CheckForCommonProblems.py'].as_string())
        
        # Re-enable the modal views script
        CP.use_modal_views = True
    
        return {"FINISHED"}
    

# Optional second FITS file for multi-volume display
class SecondFileBrowserButton(Operator, ImportHelper):
    bl_idname = 'secondfilebrowser.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open file'                    # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Browse for FITS files' # Set the tooltip
    
    filter_glob = StringProperty(default='*.fits;*.FITS;*.fit;*.FIT', options={'HIDDEN'})
 
    # What the button actually does
    def execute(self, context):
        # Set the value stored in the GUI string - use only the filename
        bpy.data.scenes['Blender Data'].custom_props.second_fits_file = os.path.basename(self.filepath)
        # Use a global variable to hold the full path to the file. Not really necessary since we'll be working in this same 
        # directory anyway, but useful in general
        bpy.data.scenes['Blender Data'].custom_props.secondfullfilename = self.filepath

        # Set the filecheck to be the Secondary file and run the fixing script. This checks for excessive HISTORY keywords in
        # the FITS header and 4-axes arrays, warning the users to use a correction script if necessary        
        CP.filecheck = 'Secondary'
        exec(bpy.data.texts['CheckForCommonProblems.py'].as_string())
    
        return {"FINISHED"}

    
# Operation of the cut button
class GetCutButton(bpy.types.Operator):
    bl_idname = 'get.cut'                   # Name of operator
    bl_label = 'Get cut value'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get the data range to display. Everything below the minimum will be invisible; everything above the maximum will be saturated' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        CP = bpy.data.scenes['Blender Data'].custom_props
        
        # Only proceed if the file selected is valued
        if os.path.isfile(CP.fullfilename) == False:
            print('FITS file',CP.fullfilename,'not found ! Please choose a valid FITS file using the file brower in the uppermost panel.')
            popup('No valid FITS file selected', "File not set")
                   
        else:
            # Set to use the main FITS file
            bpy.data.scenes['Blender Data'].custom_props.whichfitscut = 'First'            
            exec(bpy.data.texts['GetCut.py'].as_string())
        
        return {"FINISHED"}
    

# Operation of the second cut button
class GetSecondCutButton(bpy.types.Operator):
    bl_idname = 'getsecond.cut'                  # Name of operator
    bl_label = 'Get cut value'                   # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get the data value above which the display will saturate' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        CP = bpy.data.scenes['Blender Data'].custom_props        
        
        # Only proceed if the SECOND file is valid
        if os.path.isfile(CP.secondfullfilename) == False:
            print('Secondary FITS file',CP.secondfullfilename,'not found ! Please choose a valid file.')
            popup('No valid FITS file selected', "File not set")
                    
        else:
            # Set to use the secondary FITS file
            CP.whichfitscut = 'Second'
            # Run the internal script
            exec(bpy.data.texts['GetCut.py'].as_string())
        
        return {"FINISHED"}
    
    
# Operation of the main loading button
class MainLoadButton(bpy.types.Operator):
    bl_idname = 'load.data'               # Name of operator
    bl_label = 'Main loading button'      # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Load the data using the specified options (including the advanced options)' # Set the tooltip

    # What the button actually does
    def execute(self, context): 
        # Simplify syntax
        CP = bpy.data.scenes['Blender Data'].custom_props 
        AP = bpy.data.scenes['Blender Data'].analysis_props  
                        
        # Call the script to load the data, which in turn calls other scripts as needed  
        exec(bpy.data.texts['LoadDataButton.py'].as_string())
        
        # Possibility that some images attempted to load were not found. The script(s) just called print a warning to the
        # terminal but we need to raise the pop-up here (can't be done in the internal scripts because Blender insists on
        # continuing). Also disable the view of the FITS file to really make it explicit to the user that something has gone
        # wrong
        if CP.missingimagesflag == True:
            popup('WARNING : Not all images loaded ! See console for details', 'File error !')
            print('WARNING : Missing image files ! View of the FITS file has been disabled. You can manually enable it in the "Analysis" tab, "Files" panel, but note that some or all data may be missing.')
            print('See the "MissingImages.txt" file for a complete list of the missing image files.')
            
            # Disable the view of the FITS file
            AP.show_fits = False
            
            popup('Not all images could be loaded, see terminal','Data loading error !')
            
        print('NOTE : Any messages about "DAG zero" can be safely ignored.') 
        
        # Reset the flag for the next attempt
        CP.missingimagesflag = False
                          
        # Update the scene to ensure the flag is updated as well
        bpy.context.scene.update()
                                
        return {"FINISHED"} 
    

# Operation of the second loading button, which only operates on the secondary FITS file. Calls the main load.data routine
# above; the functionality here just checks the user has chosen valid parameters
class SecondLoadButton(bpy.types.Operator):
    bl_idname = 'load.seconddata'         # Name of operator
    bl_label = 'Main loading button'      # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Loads data ONLY for the secondary FITS file using the specified options (including the advanced options). If the primary FITS file is already loaded, the secondary will be overlaid. The primary file is left unaltered' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        CP = bpy.data.scenes['Blender Data'].custom_props
        
        # Disable loading the main FITS file
        CP.do_main = False
        
        # Check secondary FITS file is specified
        if CP.second_fits_file == '*.fits, .FITS, .fit, .FIT' or CP.secondfullfilename == '':
            popup('No FITS file specified !', 'No file !')
            print('Please select a secondary FITS file to load, or nothing will happen.')
        
        # Give an error if multi-component switch not enabled
        if CP.multi_component == False:
            popup('Multi-component mode not enabled ! See console', "Wrong mode !")
            print('To load the secondary FITS file, enable multi-component toggle on the left.')#
            print('Note that loading the secondary FITS file in this way only works for multi-volume mode. To use the')
            print('second file in Colour mode, use the main "Load data" button in the Loading panel above.')
        
        # Only proceed in multi-volume mode, if the second FITS file is enabled
        if CP.multi_component == True:
            if CP.multivol_mode == 'Volume':
                # Enable loading the second data set
                CP.do_second = True
                # Run the main loading routine
                bpy.ops.load.data()
            # In Colour mode, explain to the user why this doesn't work
            if CP.multivol_mode == 'Colour':
                popup('Requires multi-volume mode enabled - see console', "Wrong mode !")
                print('This button allows rendering and display of a completely separate volume in addition to the main file.')
                print('You have currently selected Colour mode, which uses the second file only to generate colour information.')
                print('To use Colour mode, use the main "Load data" button in the Loading panel above.')
            
        # Re-enable loading the main FITS file, so that calls to the main load button will work as expected
        CP.do_main = True
        
        return {"FINISHED"} 


# Operation of the auto import button
class AutoImportButton(bpy.types.Operator):
    bl_idname = 'auto.import'              # Name of operator
    bl_label = 'Auto import button'        # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Scared ? Confused ? This will automatically select sensible options and the load the data for you, assuming you want a single FITS file in 3D'
    
    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        CP = bpy.data.scenes['Blender Data'].custom_props

        # Check the primary FITS file exists
        if os.path.isfile(CP.fullfilename) == False:
            print('FITS file',CP.fullfilename,'not found ! Please choose a valid FITS file using the file brower in the uppermost panel.')
            popup('FITS file not found !', "File not found !")
        
        if os.path.isfile(CP.fullfilename) == True:
            # Set sensible display parameters
            exec(bpy.data.texts['SetSensibleDisplay.py'].as_string())
          
            # Set the cut button to use the primary FITS file
            CP.whichfitscut = 'First'
                
            # Get the data levels (percentages set in the SensibleDisplay script above)
            exec(bpy.data.texts['GetCut.py'].as_string())
        
            print('Running conventional import...')
            # Ensure we only import the primary FITS file
            CP.do_main = True
            CP.multi_component  = False
            
            bpy.ops.load.data()
        
        return {"FINISHED"}
    
    
# Operation of the quick preview button
class QuickPreviewButton(bpy.types.Operator):
    bl_idname = 'quick.preview'              # Name of operator
    bl_label = 'Quick preview button'        # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Loads the data using the settings given, but only for the shortest projection. Useful for checking if parameters are sensible'
    
    # What the button actually does
    def execute(self, context):           
        # Simplify syntax
        CP = bpy.data.scenes['Blender Data'].custom_props
        
        # Simple check parameter, set to True only when all the specified files are proven to exist
        okaytoproceed = False
        
        print('Loading data with given setting but only for the shortest projection...')
        
        # Check the primary FITS file exists
        if os.path.isfile(CP.fullfilename) == False:
            print('FITS file',CP.fullfilename,'not found ! Please choose a valid FITS file using the file brower in the uppermost panel.')
            popup('FITS file not found !', "File not found !")
        
        # If the primary does exist, provisionally allow things to continue...    
        if os.path.isfile(CP.fullfilename) == True:
            okaytoproceed = True
        
        # However, if we're using multi-volume data, we also need to check the secondary file
        if CP.multi_component == True:
            if os.path.isfile(CP.secondfullfilename) == False:
                print('Secondary FITS file',CP.fullfilename,'not found ! You have enabled multi-component mode but the specified file does not exist. Please disable or choose a valid file.')
                popup('FITS file not found !', "File not found !")  
                okaytoproceed = False
        
        # No need to do anything else if multi-component not used, or is used and the file is found - check is already set to
        # True
        
        if okaytoproceed == True:             
            # Write the FITS header
            print('Writing FITS header to human-readable file...')
            exec(bpy.data.texts['WriteHeader.py'].as_string())
            
            print('Finding shortest projection...')
            # Note we have to call this script by the ctx method. If we don't, it complains that the variable setslices is
            # undefined even though it is unambiguously present ! A similar problem affects CheckBlanks.py
            text = bpy.data.texts['SetShort.py']
            ctx = bpy.context.copy()
            ctx['edit_text'] = text
            bpy.ops.text.run_script(ctx)
                                   
            # Loading data...      
            bpy.ops.load.data()
               
        return {"FINISHED"}


# Operation of the generate velocity maps button. Also removes them depending on the velocity_map checkbox
class ApplyVmapsButton(bpy.types.Operator):
    bl_idname = 'apply.vmaps'                # Name of operator
    bl_label = 'Generate / apply'            # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Applies (and if necessary generates) or removes the specified velocity map, based on the checkbox. Does not reload any other images or alter any other settings. NOTE : Only applies to the currently-visble mode (2D or 3D)'
    
    # What the button actually does
    def execute(self, context):
        # Only proceed if not using heightfields (operations aren't compatible, and it's not just worth the effort to fix)
        if bpy.data.scenes['Blender Data'].custom_props.use_heightfields == True:
            popup('Must disable heightfields before altering velocity maps !', 'Heightfields enabled !')
            print('Sorry ! For reasons I just can\'t be bothered to figure out, any change to the velocity maps must be carried out with heightfields DISABLED.')
        else:    
            exec(bpy.data.texts['ApplyVMaps.py'].as_string())        
        return {"FINISHED"}
    

# Operation of the apply changes button. Functionally identical to settextures_func, but as this is a button, we need a 
# different setup for the code
class ApplyChangesButton(bpy.types.Operator):
    bl_idname = 'apply.alpha_changes'               # Name of operator
    bl_label = 'Apply all changes'            # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Apply all display changes (including those in other panels)' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['SetTextureModes.py'].as_string())                              
        return {"FINISHED"}


# Operation of the save display file button
class SaveDisplayFileButton(bpy.types.Operator):
    bl_idname = 'save.displayfile'               # Name of operator
    bl_label = 'Save display file'               # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Save all the display settings to a file' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['SaveGUIDisplayFile.py'].as_string())        
        return {"FINISHED"}


# Operation of the load display file button
class LoadDisplayFileButton(bpy.types.Operator):
    bl_idname = 'load.displayfile'               # Name of operator
    bl_label = 'Load display file'               # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Load the display settings from a previous file' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['LoadGUIDisplayFile.py'].as_string())
                      
        return {"FINISHED"}
                

# Operation of the tutorial button
class TutorialButton(bpy.types.Operator):
    bl_idname = 'watch.tutorial'       # Name of operator
    bl_label = 'Tutorial'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Confused ? See everything here explained in a series of video tutorials' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        webbrowser.open('https://youtube.com/playlist?list=PLvcVebuaReh3KP4ryiEZKhavTC_9t7N4_&si=cjXNxoo9oeoDXaM5')
        return {"FINISHED"}


# Operation of the manual button
class ManualButton(bpy.types.Operator):
    bl_idname = 'read.manual'        # Name of operator
    bl_label = 'Manual'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='For detailed explanations of how everything works, see the manual' # Set the tooltip

    # What the button actually does
    def execute(self, context):
        webbrowser.open('http://frelled.wikidot.com/start')       
        return {"FINISHED"}
    


# PART TWO - UPDATE FUNCTIONS, CALLED BY VALUE SLIDERS AND TOGGLE BUTTONS

# Operation of the viewmode selector
def viewmode_func(self, context):
    exec(bpy.data.texts['ViewModeButton.py'].as_string())       


# Operation of the opacity slider
def set_opacity(self, context):
    # Run the "apply changes" operator
    bpy.ops.apply.alpha_changes()
    

# Operation of the clip alpha slider, so it will actually set the clip alpha
def set_clipalpha_func(self, context):
    CP = bpy.data.scenes['Blender Data'].custom_props
    prefs = bpy.context.user_preferences.system
    prefs.gl_clip_alpha = CP.clip_alpha
    
    # Hide/reveal isosurfces
    for ob in bpy.data.objects:
        if '_isosurf' in ob.name:
            obmat = ob.material_slots[0].material
            if obmat.alpha < CP.clip_alpha:
                ob.hide = True
                ob.hide_render = True
                
            if obmat.alpha >= CP.clip_alpha:
                ob.hide = False
                ob.hide_render = False
    

# Set viewport shading mode
def shadingmode_func(self, context):
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            viewingarea = area
            break 
        
    space = viewingarea.spaces[0]
    
    space.viewport_shade = bpy.data.scenes['Blender Data'].custom_props.shadingmode
    

# Set viewport shading mode for heightfields
def hshadingmode_func(self, context):
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            viewingarea = area
            break 
        
    space = viewingarea.spaces[0]
    
    space.viewport_shade = bpy.data.scenes['Blender Data'].custom_props.hshadingmode
    
    # If wireframe modes selected, toggle edit mode for heightfields (should force wireframe display to update correctly)
    # This is already done when the heightfield objects are created, however it is necessary to do it here as well 
    if bpy.data.scenes['Blender Data'].custom_props.hshadingmode == 'WIREFRAME':
        for ob in bpy.context.scene.objects:
            if 'heightfield' in ob.name:
                # Check that the object is on a visible layer (can't do the edit mode toggle on a different layer)
                if (bpy.data.scenes['2D'].layers[0] == True and ob.layers[0] == True) or (bpy.data.scenes['2D'].layers[1] == True and ob.layers[1] == True) or (bpy.data.scenes['2D'].layers[2] == True and ob.layers[2] == True):
                    bpy.context.scene.objects.active = ob
                    bpy.ops.object.editmode_toggle()
                    bpy.context.scene.update()
                    bpy.ops.object.editmode_toggle()
                    bpy.context.scene.update()
                    
                    
# Operation of the colour and alpha sliders for each FITS file
def setprimecolour_func(self, context):  
    bpy.ops.apply.alpha_changes()
    
def setprimealpha_func(self, context):  
    bpy.ops.apply.alpha_changes()
    
def setsecondcolour_func(self, context): 
    bpy.ops.apply.alpha_changes()
    
def setsecondalpha_func(self, context):  
    bpy.ops.apply.alpha_changes()
        
                               
# Enable/generate heightfields
def enableheights_func(self, context):
    exec(bpy.data.texts['EnableHeights.py'].as_string())
        
                         
# Set the heightfield scaling multiplication factor    
def scaleheight_func(self, context):
    # To change to the new value, just change the frame and then go back again
    # Advance the frame by 1
    bpy.data.scenes['2D'].frame_current = bpy.data.scenes['2D'].frame_current + 1
        
    # Rewind the frame by 1
    bpy.data.scenes['2D'].frame_current = bpy.data.scenes['2D'].frame_current - 1    
  

# Set how the different maps are displayed
def settextures_func(self, context):
     exec(bpy.data.texts['SetTextureModes.py'].as_string())



# PART THREE - CUSTOM PROPERTIES  

# Define the properties for our custom buttons and parameters. Will be assigned the prefix custom_props, see the register 
# subroutine below
class CustomPropertyGroup(bpy.types.PropertyGroup):
    # We'll use a string for FITS file. 'fits_file' is the name of the string box - the actual string is 
    # custom_props.fits_file. 
    # 'name' is an optional label shown in the GUI, here set to nothing so the box is nice and big. 
    # 'Description" sets the tool tip (I think there is inconsistency in when "description" should be set - for some it's 
    # associated with the property set here, and for others it's associated with the button operation set above. This is a 
    # Blender idiosyncracy, not my dodgy coding !)
    fits_file = bpy.props.StringProperty(name='', default='*.fits, .FITS, .fit, .FIT', description='Specify FITS file to work with (may be different from data displayed)')
    
    # The GUI shows only the filename. The full file name includes the directory (not shown anywhere in the GUI)
    fullfilename = bpy.props.StringProperty(name='', default='')
    
    
    # Whether we want the cut for the first or second FITS file (not shown in the GUI, does not need a default value as this 
    # will be set whenever a cut button is pressed)
    whichfitscut = bpy.props.StringProperty(name='')

    # For the cut slider we use hard min/max values since it works in percentages. Use integers since we don't require high 
    # precision (user can manually edit the data value itself if they need to)
    upper_cut_slider = bpy.props.IntProperty(name='Upper', min=0, max=100, default=95, description='Percentage level of upper data upper display range')
    # Useful to find the mid-point of the data as well, in case not baselined to zero
    lower_cut_slider = bpy.props.IntProperty(name='Lower', min=0, max=100, default=50, description='Percentage level of lower data upper display range')
    # For the actual data display ranges, we use soft limits which restict the mouse input but not the keyboard. These are 
    # floats since high precision is required
    dmin = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, default=0.001, description='Lowest value (all below this will be transparent). If greater than the maximum value then data above this will be opaque')
    dmax = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, default=100.0, description='Highest value (all below this will be opaque). If lower than the maximum value then data below this will be transparent')

    # Normally we'll use the same data range to set both transparency and colour, but we can also allow a different range for
    # the colours
    dcmin = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, default=0.001, description='Lowest colour data value (all below this will be the minimum colour). If greater than the maximum, then the colour scheme will be reveresed')
    dcmax = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, default=100.0, description='Highest colour data value (all below this will be maximum colour). If greater than the maximum, then the colour scheme will be reveresed')

    
    # Boolean toggle (tick box) to use logarithmic transfer function
    use_logs = bpy.props.BoolProperty(name='Log scale', default=False, description='Use a logarithmic scale for the colour transfer function (default is linear)')

    # EnumerateProperties used for drowdown menu. Syntax is ID, label, description.
    # ID is the script-internal name of the property, the thing we actually access.
    # Label is what's shown directly in the GUI.
    # Description is what's shown in the tooltip.      
    ColourScheme = bpy.props.EnumProperty(items = [('gray', 'Grey', 'Simple greyscale'), ('hot', 'Hot', 'Fiery colours'),('cold', 'Cold', 'Blue fire'),('fire','Fire','Even more fiery'),('red','Red','Simply red'),('yellow','Yellow','Basic yellow'),('green','Green','Always more so on the other side'),('cyan','Cyan','Blue but with a more pretentious name'),('purple','Purple','Like Mace Windu\'s lightsabre'),('highcont','High contrast','Greyscale for very low dynamic range'),('jet','Basic rainbow','A nice rainbow'),('RdBu','Red-white-blue','Red, white and blue'),('cool','Blue-purple','Cyan through magenta'),('RdYlBu','Red-yellow-blue','Exactly what it sounds like'),('RdYlGn','Red-yellow-green','Exactly what it sounds like'),('Spectral','Spectral','Pale, subtle rainbow'),('viridis','Viridis','Dark purple through green and yellow'),('plasma','Plasma','Purple through yellow'),('hsv','Cyclic rainbow','Lowest and highest values have the same colour'),('brg','Blue-red-green','Dark blue through red and bright green'),('gist_rainbow','Bright rainbow','More quantised, brighter rainbow'),('rainbow','Pale rainbow','Smooth, pale rainbow'),('nipy_spectral','Quantised rainbow','Dark, quantised rainbow'),('prism','Rapid cyclic rainbow','Multiple repeating rainbows'),('Accent','Quantised colours','Series of discrete colours'),('PuOr','Orange-purple','Orange through white and then purple'),('autumn','Autumn','Pure red through yellow')], default='gray', name='Primary data colour scheme', description='Colour scheme')
    # Here the actual property name corresponds to the matplotlib/custom name.
    # The displayed name is generally more descriptive.

    # Toggle button to select 2D or 3D mode. This is set up in the same way as a drop-down menu, but the "expand=True" 
    # keyword is used when placing the GUI button itself (see below for the Panel class which actually draws things)
    viewmode = bpy.props.EnumProperty(items=[('2D', '2D', '2D - data will be shown as an animated sequence of images'),('3D', '3D', '3D - data will be shown as a full volumetric display')],default='3D', name='Viewing mode', description='Display the data volumetrically (3D) or slice by slice (2D). You can swtich between modes, but get a slight performance increase if you save and re-open in the mode you want to use', update=viewmode_func)

    # Whether to automatically hide the objects based on the current projection and frame. Only used in 2D mode, but linking
    # objects to scenes (and other operations) automatically enables that scene. This causes the background animation script
    # to hide objects even when unnecessary, so an explicit parameter should prevent that. This will ONLY be invoked when
    # using the toggle buttons, not when the scene is changed by some another means
    auto_hide = bpy.props.BoolProperty(name='', default=False)
    
    # Whether we need to evalutate mask visibility at all
    check_masks = bpy.props.BoolProperty(name='', default=True)

    # Set the maximum opacity level as a float slider
    alpha = bpy.props.FloatProperty(name='Opacity', min=0.0, max=1.0, default=0.1, description='Maximum opacity level (0 = transparent, 1 = opaque)', update=set_opacity)

     # Set the clip alpha level as a float slider
    clip_alpha = bpy.props.FloatProperty(name='Clip Alpha', min=0.0, max=1.0, step=0.01, default=0.0, description='Clip all values below this opacity to be completely transparent', update=set_clipalpha_func)
   
    # Base colour of material as a colour picker
    base_colour = bpy.props.FloatVectorProperty(name='Colour',subtype='COLOR',default=(1.0,1.0,1.0),soft_min=0.0,soft_max=1.0,description='Base colour of the material (click to open picker). Can be useful for altering greyscale maps without re-rendering. Note that colour values can be set above 1.0 to give brighter colour schemes. Use "Apply all changes" to update')

    # Projections to export. These are booleans, which will use a toggle parameter to set them as labelled boxes rather than 
    # tickboxes (see Panel class where these are drawn)
    e_xy = bpy.props.BoolProperty(name='XY', default=True, description='Export the XY projection')
    e_xz = bpy.props.BoolProperty(name='XZ', default=True, description='Export the XZ projection')
    e_zy = bpy.props.BoolProperty(name='ZY', default=True, description='Export the ZY projection')

    # Projections to import
    i_xy = bpy.props.BoolProperty(name='XY', default=True, description='Import the XY projection')
    i_xz = bpy.props.BoolProperty(name='XZ', default=True, description='Import the XZ projection')
    i_zy = bpy.props.BoolProperty(name='ZY', default=True, description='Import the ZY projection')

    # How to apply colours and transparency to the material for both files, set as toggles
    maincolourmode = bpy.props.EnumProperty(items=[('MIX', 'Mix', 'Mix colour map with base material colour'),('MULTIPLY', 'Multiply', 'Multiply base material colour by colour map values'),('ADD', 'Add', 'Add colour map values to base material colour')],default='MULTIPLY', name='Colour mode', description='Choose whether the generated colour map should multiply, mix with, or add to the base material colour', update=settextures_func)
    mainalphamode  = bpy.props.EnumProperty(items=[('MIX', 'Mix', 'Mix alpha map with base material transparency level'),('MULTIPLY', 'Multiply', 'Multiply base material transparency by alpha map values'),('ADD', 'Add', 'Add transparency map values to base material opacity')],default='MULTIPLY', name='Alpha mode', description='Choose whether the generated transparency map should multiply, mix with, or add to the base material colour', update=settextures_func)
    secondcolourmode = bpy.props.EnumProperty(items=[('MIX', 'Mix', 'Mix colour map with base material colour'),('MULTIPLY', 'Multiply', 'Multiply base material colour by colour map values'),('ADD', 'Add', 'Add colour map values to base material colour')],default='MULTIPLY', name='Colour mode', description='Choose whether the generated colour map should multiply, mix with, or add to the base material colour', update=settextures_func)
    secondalphamode  = bpy.props.EnumProperty(items=[('MIX', 'Mix', 'Mix alpha map with base material transparency level'),('MULTIPLY', 'Multiply', 'Multiply base material transparency by alpha map values'),('ADD', 'Add', 'Add transparency map values to base material opacity')],default='MULTIPLY', name='Alpha mode', description='Choose whether the generated transparency map should multiply, mix with, or add to the base material colour', update=settextures_func)
    
    # Stretch to cube (tickbox)
    do_stretch = bpy.props.BoolProperty(name='Stretch to cube', default=True, description='Stretch the Z axis to be the same length as the X axis')

    # Use sparse sampling (tickbox)
    # If one, use smallest projection; if greater, reduce slices further by this factor.
    sparse_sample = bpy.props.IntProperty(name='Sparse factor', min=0, max=10, default=1, description='In 3D mode, only render every nth slice. 0 = disable. 1 = try to equalise number of slices to that of the shortest projection. Not available in 2D mode (note : changing viewing modes will reset this parameter !)')# update=sparse_func)
    
    # Viewport shading mode
    shadingmode = bpy.props.EnumProperty(items=[('BOUNDBOX', 'Box', 'Display all objects as simple bounding boxes'), ('WIREFRAME', 'Wireframe', 'Objects shown as wireframe outlines'), ('SOLID', 'Plain surfaces', 'Show objects as uniform-colour surfaces'), ('TEXTURED', 'Textured', 'Objects are shown as surfaces with image textures'), ('MATERIAL', 'Material', 'Show objects with full material properties'), ('RENDERED', 'Rendered', 'Show objects as they would appear in a full render')], default='TEXTURED', name='Shading mode', description='Different methods for displaying the realtime 3D view. "Solid" is useful for isosurfaces while "textured" must be used to show the FITS file properly. Other options are not yet recommended', update=shadingmode_func)


    # Use velcoity map (tickbox)
    velocity_map = bpy.props.BoolProperty(name='Enable', default=False, description='While creating the main flux map, generate and apply an additional colour map to the z-axis. Completely replaces any other colours. To manually update without reloading the entire data set, use the buttons on the left')

    # Velocity map menu
    VColourScheme = bpy.props.EnumProperty(items = [('gray', 'Grey', 'Simple greyscale'), ('hot', 'Hot', 'Fiery colours'),('cold', 'Cold', 'Blue fire'),('fire','Fire','Even more fiery'),('red','Red','Simply red'),('yellow','Yellow','Basic yellow'),('green','Green','Always more so on the other side'),('cyan','Cyan','Blue but with a more pretentious name'),('purple','Purple','Like Mace Windu\'s lightsabre'),('highcont','High contrast','Greyscale for very low dynamic range'),('jet','Basic rainbow','A nice rainbow'),('RdBu','Red-white-blue','Red, white and blue'),('cool','Blue-purple','Cyan through magenta'),('RdYlBu','Red-yellow-blue','Exactly what it sounds like'),('RdYlGn','Red-yellow-green','Exactly what it sounds like'),('Spectral','Spectral','Pale, subtle rainbow'),('viridis','Viridis','Dark purple through green and yellow'),('plasma','Plasma','Purple through yellow'),('hsv','Cyclic rainbow','Lowest and highest values have the same colour'),('brg','Blue-red-green','Dark blue through red and bright green'),('gist_rainbow','Bright rainbow','More quantised, brighter rainbow'),('rainbow','Pale rainbow','Smooth, pale rainbow'),('nipy_spectral','Quantised rainbow','Dark, quantised rainbow'),('prism','Rapid cyclic rainbow','Multiple repeating rainbows'),('Accent','Quantised colours','Series of discrete colours'),('PuOr','Orange-purple','Orange through white and then purple'),('autumn','Autumn','Pure red through yellow')], default='jet', name='Velocity colours', description='Velocity colour scheme')

    # Use second FITS file (tickbox). Uses the settextures_func update function so it can be instantly removed
    multi_component = bpy.props.BoolProperty(name='Use second FITS file', description='Optionally use a second FITS file to generate a second colour map, for multi-volume rendering', update=settextures_func)

    # Multi-volume options : use the second map only for colour, or as a full-fledged second volume
    multivol_mode = bpy.props.EnumProperty(items=[('Colour', 'Colour', 'Use the first FITS file ONLY for transparency and the second FITS file ONLY for colour. IMPORTANT : Be sure to set the COLOUR ranges for the second file !'),('Volume', 'Volume', 'Overlay the second FITS file as fully independent volumetric data, using all available colour and transparency options')],default='Colour', name='Mult-component mode', description='Display choices for the second FITS file.')

    # Use logarithmic transfer function for second FITS file
    use_mvlogs = bpy.props.BoolProperty(name='Log scale', default=False, description='Use a logarithmic scale for the colour transfer function (default is linear)')
    
    # Second FITS file for multi-volume display (string filename)
    second_fits_file = bpy.props.StringProperty(name='', default='*.fits, .FITS, .fit, .FIT', description='Specify FITS file to use as a secondary component')
    secondfullfilename = bpy.props.StringProperty(name='', default='')


    # Cut level for second FITS file (integer slider, greater precision not required)
    second_cut_slider = bpy.props.IntProperty(name='Cut level', min=0, max=100, default=95, description='Percentage level of data upper display range')

    # Second colour map menu for multi-volume display
    MColourScheme = bpy.props.EnumProperty(items = [('gray', 'Grey', 'Simple greyscale'), ('hot', 'Hot', 'Fiery colours'),('cold', 'Cold', 'Blue fire'),('fire','Fire','Even more fiery'),('red','Red','Simply red'),('yellow','Yellow','Basic yellow'),('green','Green','Always more so on the other side'),('cyan','Cyan','Blue but with a more pretentious name'),('purple','Purple','Like Mace Windu\'s lightsabre'),('highcont','High contrast','Greyscale for very low dynamic range'),('jet','Basic rainbow','A nice rainbow'),('RdBu','Red-white-blue','Red, white and blue'),('cool','Blue-purple','Cyan through magenta'),('RdYlBu','Red-yellow-blue','Exactly what it sounds like'),('RdYlGn','Red-yellow-green','Exactly what it sounds like'),('Spectral','Spectral','Pale, subtle rainbow'),('viridis','Viridis','Dark purple through green and yellow'),('plasma','Plasma','Purple through yellow'),('hsv','Cyclic rainbow','Lowest and highest values have the same colour'),('brg','Blue-red-green','Dark blue through red and bright green'),('gist_rainbow','Bright rainbow','More quantised, brighter rainbow'),('rainbow','Pale rainbow','Smooth, pale rainbow'),('nipy_spectral','Quantised rainbow','Dark, quantised rainbow'),('prism','Rapid cyclic rainbow','Multiple repeating rainbows'),('Accent','Quantised colours','Series of discrete colours'),('PuOr','Orange-purple','Orange through white and then purple'),('autumn','Autumn','Pure red through yellow')], default='hot', name='Secondary data colour scheme', description='Secondary colour scheme')

    # Data range for second file in multi-volume display
    mdmin = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, default=0.001, description='Lowest value (all below this will be transparent). NOT USED in "Colour" mode, use the Colour boxes below instead !')
    mdmax = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, default=100.0, description='Highest value (all below this will be opaque). NOT USED in "Colour" mode, use the Colour boxes below instead !')

    # Error message that can be accessed by other scripts
    whoops = bpy.props.StringProperty(name='', default='')
    
    # Whether to use a different display range for the colour for the main file
    diff_colourrange = bpy.props.BoolProperty(name='Diff. cols', default=False, description='Use a different data range to set the colours (default is to use the same as the transparency). If not set, the adjacent data boxes will be ignored.')
    
    # Whether the colour should use a logarithmic scale for the main file
    log_colours = bpy.props.BoolProperty(name='Log cols', default=False, description='Use a logarithmic transfer function for the colours (can have linear transparency and logarithmic colours, or vice-versa)')
 
    # Similar colour options for the optional second file
    diff_mcolourrange = bpy.props.BoolProperty(name='Diff. cols', default=False, description='Use a different data range to set the colours (default is to use the same as the transparency). If not set, the adjacent data boxes will be ignored.')
    log_mcolours = bpy.props.BoolProperty(name='Log cols', default=False, description='Use a logarithmic transfer function for the colours (can have linear transparency and logarithmic colours, or vice-versa)')
    dcmmin = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, default=0.001, description='Lowest colour data value (all data below this will be the minimum colour)')
    dcmmax = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, default=100.0, description='Highest colour data value (all data above this will be the maximum colour)')

    # Control how much the primary and secondary FITS files affect the colour and alpha values
    primecolr = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=1.0, default = 1.0, description='Set how much the primary FITS file affects the colour', update=setprimecolour_func)
    primealph = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=1.0, default = 1.0, description='Set how much the primary FITS file affects the opacity', update=setprimealpha_func)
    secndcolr = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=1.0, default = 1.0, description='Set how much the secondary FITS file affects the colour', update=setsecondcolour_func)
    secndalph = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=1.0, default = 1.0, description='Set how much the secondary FITS file affects the opacity', update=setsecondalpha_func)


    # File name and full path for the display file
    display_filename = bpy.props.StringProperty(name='', default='*.txt', description='Display settings can be stored in a file in case you somehow forget them')
    display_filepath = bpy.props.StringProperty(name='', default='')
    
    
    # Heightfield options
    # Boolean toggle (tick box) to enable generation/display of heightfields
    use_heightfields = bpy.props.BoolProperty(name='Generate / enable', description='Show the data as a height map displaced according to the data value. Data must first be loaded as conventional planes (in at least one projection) before this will be applied', default=False, update=enableheights_func)

    # Scaling factor for the displacement
    scaleheight = bpy.props.FloatProperty(name='Scale factor', soft_min=0.0, soft_max=10.0, default=1.0, description='Displacement is set by the standard deviation, scaled by this amount', update=scaleheight_func)

    # Type of scaling to use 
    ScaleType = bpy.props.EnumProperty(items = [('linear', 'Linear', 'Displace the data directly according to its value'), ('log', 'Logarithmic', 'Scale the data logarithmically before displacement. In this case the data is first normalised to the range specified in the Main Display Settings panel above'), ('sqrt', 'Square root', 'Transform the data by a square root function before displacement. In this case the data is first normalised to the range specified in the Main Display Settings panel above')], default='linear', name='Scaling ', description='Method of scaling the data for displacement', update=scaleheight_func)

    # Display mode. Direct copy of "shadingmod", but for a nicer display this one includes a name
    hshadingmode = bpy.props.EnumProperty(items=[('WIREFRAME', 'Wireframe', 'Heightfields shown as wireframe outlines'), ('SOLID', 'Plain surfaces', 'Show heightfields as plain grey surfaces'), ('TEXTURED', 'Textured', 'Heightfields are shown as surfaces coloured using the image textures already generated from the data')], default='TEXTURED', name='Shading mode', description='Choose whether to show the heightfields as wireframes, grey surfaces, or fully textured surfaces', update=hshadingmode_func)
    
    # Property not shown in the GUI, setting whether there are enough blank meshes or not   
    enough_blanks = bpy.props.BoolProperty(name='', default=True)
    
    # Property not shown in the GUI, setting whether we can use WCS axes or not. This can be verified from the FITS header 
    # and from the size of the region   
    good_wcs = bpy.props.BoolProperty(name='', default=True)
    
    # Property not shown in the Display GUI to control whether we need to run the modal views script or not. This IS shown in
    # the Developer GUI, hence the name and description for the button text and tooltip
    use_modal_views = bpy.props.BoolProperty(name='Auto views', default=True, description='Automatically select which layers to display')
    
    # Property not shown in the GUI, to allow the Load Images script to avoid loading in the main textures (i.e. so can only 
    # load the velocity maps without needing a separate script)
    use_main_textures = bpy.props.BoolProperty(name='', default=True)
    
    # Not shown in the GUI - a check as to whether we need to write the FITS header and produce the axes or not
    do_headeraxes = bpy.props.BoolProperty(name='', default=True) 
    
    # Non-GUI : parameters to set whether to load the primary and/or secondary FITS files
    do_main = bpy.props.BoolProperty(name='', default=True) 
    do_second = bpy.props.BoolProperty(name='', default=False) 
    
    # Non-GUI : used for 3D/2D toggle button, to override frame-changing region visibility behaviour
    mode_change = bpy.props.BoolProperty(name='', default=False)
    
    # Non-GUI : used for the TxSz (font scale) parameter, so that the update function can effectively be disabled
    doupdatescales = bpy.props.BoolProperty(name='', default=True)
    
    # Non-GUI : flag in case any images couldn't be loaded
    missingimagesflag = bpy.props.BoolProperty(name='', default=False)
    
    # Non-GUI : file compatibility check, used for setting which one to send to the CheckForCommonProblems.py script
    filecheck = bpy.props.StringProperty(name='', default='Main')
    
    # FOR THE ANALYSIS MENU
    # Sets whether we need the axes for the whole cube or a region
    axistype = bpy.props.StringProperty(name='', default='Cube')
    # Set the spectral axis convention
    velcon = bpy.props.EnumProperty(items=[('optical', 'Optical velocity (km/s)', 'Optical velocity convention'),('radio', 'Radio velocity (km/s)', 'Radio velocity convention'),('MHz', 'Frequency (MHz)', 'Frequency in MHz'), ('GHz', 'Frequency (GHz)', 'Frequency in GHz'), ('native', 'Native', 'Use whatever units the FITS header uses. If in frequency, will automatically set MHz or GHz depending on the range')],default='native', name='Spectral axis type', description='Choose the spectral axis units')
    # Write rest frequency to header file !!!



# PART FOUR - DRAW THE GUI ITSELF

# Display section. Here the panels and their buttons are all drawn within the first custom tab of the tool shelf.
# Main display options
class MainDisplayToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel1"          # Not sure if needed
    bl_label = "Main display settings"  # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Display"        # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        # First the file browser 
        # Add an extra label
        row = layout.row(align=False)
        row.label(text='Select FITS file to view')
        row.operator("helpfiles.button", icon='QUESTION', text='')
        # Start a new row. Align=True means that all buttons created on this row will be in contact with each other.
        row = layout.row(align=True)
        # Add the box showing the custom string, i.e. the filename
        row.prop(bpy.data.scenes['Blender Data'].custom_props, 'fits_file')
        # Add the file loading button. First parameter refers to bl_idname in the the above Classes
        row.operator("filebrowser.button", icon='FILE_FOLDER', text='')
        # Size of buttons seems to be automatically sensible. I guess if we added text to the icon button it wouldn't work 
        # so well.
        
        # Data display options shown in two columns
        split = layout.split()
        col1 = split.row(align=False)
        # Use the viewmode toggle (2D or 3D display). The 'expand=True' displays it as a toggle button instead of a dropdown 
        # menu
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'viewmode', expand=True)
        col2 = split.row(align=True)
        # Tickbox to use logarithmic colour transfer functions
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'use_logs')
                
        # New row for the get level button and percentage level sliders
        split = layout.split()
        # First section will not have alignment, so as to leave a gap for the next section (and ensure button fills the 
        # column)
        col1 = split.row(align=False)
        col1.operator('get.cut', text = 'Get data levels')
        # Next section will have alignment, so sliders are directly adjacent
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'lower_cut_slider')
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'upper_cut_slider')
        
        # New row for the colour menu and data display range
        split = layout.split()
        # First section will not have alignment, so as to leave a gap for the next section
        col1 = split.row(align=False)
        # Use "text = ''" to override the text label. By default this uses the "name" parameter but it looks better here if
        # the adjacent label is blank - this way we only have the internal label
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'ColourScheme', text='')
        # Next section will have alignment, so buttons are directly adjacent
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'dmin')
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'dmax')
               

# Panel displaying the loading buttons
class LoadDataToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel2"                   # Not sure if needed
    bl_label = "Loading and display controls"    # Labels the panel
    bl_space_type = "VIEW_3D"                    # Main area
    bl_region_type = "TOOLS"                     # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Display"                 # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        row = layout.row(align=False)
        row.label(text='Load the file and set basic display options')
        row.operator("helpload.button", icon='QUESTION', text='')
        
        # Loading buttons (main uses all options, auto-import auto-selects sensible settings, quick preview does low 
        # resolution version)
        split = layout.split()
        col1 = split.column(align=True)
        col1.operator('load.data', text = 'Load data')
        col1.operator('auto.import', text = 'Auto import')
        col1.operator('quick.preview', text = 'Quick preview')  
        
        # Display options which can be adjusted after loading - opacity, alpha clipping, and material colour
        col2 = split.column(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'alpha')
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'clip_alpha')
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'base_colour', text='')


# Panel displaying the advanced options for users who want maximum efficiency and control (which projections to export/import,
# how to apply the maps to the materials, whether to use sparse sampling and stretching)
class AdvancedToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel3"          # Not sure if needed
    bl_label = "Advanced file options"  # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Display"        # Label of the tool tab. If already exists, panel will be merged into that tab
    bl_options = {"DEFAULT_CLOSED"}

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        row = layout.row(align=False)
        row.label(text='More control over how the file is processed')
        row.operator("helpadvancedfiles.button", icon='QUESTION', text='')        
        
        # Label two columns
        split = layout.split()
        col1 = split.row(align=True)
        col1.label(text='Export projections')
        col2 = split.row(align=True)
        col2.label(text='Import projections')
        
        # Two columns for the projection toggle buttons
        # First set which projections to export
        split = layout.split()
        col1 = split.row(align=True)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'e_xy', toggle=True)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'e_xz', toggle=True)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'e_zy', toggle=True)
        
        # In the second column set which projections to import
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'i_xy', toggle=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'i_xz', toggle=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'i_zy', toggle=True)
        
        # Use a different data range for the colour (default is to use the same as for transparency)
        split = layout.split()
        col1 = split.row(align=True)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'diff_colourrange')
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'log_colours')
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'dcmin')
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'dcmax')
        
        # Set the viewport shading mode
        split = layout.split()
        col1 = split.row(align=True)
        col1.label(text='Viewport shading mode :')
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'shadingmode', text='')
        
        # Set whether to stretch the data and whether to use sparse sampling
        layout.label(text='Stretching and sampling')
        row = layout.row(align=False)
        row.prop(bpy.data.scenes['Blender Data'].custom_props, 'do_stretch')
        row.prop(bpy.data.scenes['Blender Data'].custom_props, 'sparse_sample')
    
    
# Panel for setting the velocity colour map
class VelocityMapToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel4"          # Not sure if needed
    bl_label = "Velocity colour map"    # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Display"        # Label of the tool tab. If already exists, panel will be merged into that tab
    bl_options = {"DEFAULT_CLOSED"}

    # Draw the buttons themselves
    def draw(self, context):
        layout = self.layout
        
        row = layout.row(align=False)
        row.label(text='Add colours based on spectral axis')
        row.operator("helpvelocity.button", icon='QUESTION', text='') 
        
        split = layout.split()
        # First section will not have alignment, so as to leave a gap for the next section
        col1 = split.row(align=False)
        # Apply or remove the velocity map
        col1.operator('apply.vmaps', text = 'Update velocity maps')
        col2 = split.row(align=True)
        # Toggle for using the map at all
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'velocity_map')
        # Set the velocity map's colour scheme      
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'VColourScheme', text='')


# Panel to set the options for multi-volume display of a second FITS file. Basically identical to the first diplay panel. 
# Major difference is that user doesn't have to choose 3D/2D mode, but whether the second file should only influence colour 
# (with opacity set by the first file) or be displayed as a full volumetric overlay
class MultiVolumeToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel5"                  # Not sure if needed
    bl_label = "Multi-volume display settings"  # Labels the panel
    bl_space_type = "VIEW_3D"                   # Main area
    bl_region_type = "TOOLS"                    # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Display"                # Label of the tool tab. If already exists, panel will be merged into that tab
    bl_options = {"DEFAULT_CLOSED"}

    # Draw the buttons themselves
    def draw(self, context):
        layout = self.layout
        
        row = layout.row(align=False)
        row.label(text='Combine main with a secondary FITS file')
        row.operator("helpmulti.button", icon='QUESTION', text='') 
        
        row = layout.row(align=False)
        row.prop(bpy.data.scenes['Blender Data'].custom_props, 'multi_component')
        row.operator('load.seconddata', text='Load second volume')
        # Add the box showing the custom string, i.e. the filename
        row = layout.row(align=True)
        row.prop(bpy.data.scenes['Blender Data'].custom_props, 'second_fits_file')
        # Add the file loading button. First parameter refers to bl_idname in the the above Classes
        row.operator("secondfilebrowser.button", icon='FILE_FOLDER', text='')
        split = layout.split()
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'multivol_mode', expand=True)
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'use_mvlogs')
        
        row = layout.row(align=False)
        # Button to get the specified cut level
        row.operator('getsecond.cut', text = 'Get data levels')
        # Cut level, as an integer % (if user needs higher precision, they can manually specify in the display range)
        row.prop(bpy.data.scenes['Blender Data'].custom_props, 'second_cut_slider')
        
        split = layout.split()
        # First section will not have alignment, so as to leave a gap for the next section
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'MColourScheme', text='')  #To use current scene to hold the parameter : context.scene.custom_props
        # Next section will have alignment, so buttons are directly adjacent
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'mdmin')
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'mdmax')
        
        # Use a different data range for the colour (default is to use the same as for transparency)
        split = layout.split()
        col1 = split.row(align=True)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'diff_mcolourrange')
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'log_mcolours')
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'dcmmin')
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'dcmmax')


# Advanced options panel : how to apply colour/transparency from each FITS file
class AdvancedDisplayToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel6"                  # Not sure if needed
    bl_label = "Advanced display options"       # Labels the panel
    bl_space_type = "VIEW_3D"                   # Main area
    bl_region_type = "TOOLS"                    # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Display"                # Label of the tool tab. If already exists, panel will be merged into that tab
    bl_options = {"DEFAULT_CLOSED"}

    # Draw the buttons themselves
    def draw(self, context):
        layout = self.layout
        
        row = layout.row(align=False)
        row.label(text='Provides extreme control of each component')
        row.operator("helpadvdisp.button", icon='QUESTION', text='') 

        # Set how to apply the map to the material (multiply or mix colours)
        split = layout.split()
        col1 = split.row(align=True)
        col1.label(text='Primary FITS file')
        col1.label(text='Secondary FITS file')

        split = layout.split()
        col1 = split.row(align=True)
        col1.label(text='Opacity :')
        col1.label(text='Opacity :')
        
        split = layout.split()
        col1 = split.row(align=False)        
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'mainalphamode', expand=True)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'secondalphamode', expand=True)
        
        split = layout.split()
        col1 = split.row(align=True)
        col1.label(text='Colours :')
        col1.label(text='Colours :')        
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'maincolourmode', expand=True)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'secondcolourmode', expand=True)
        
        split = layout.split()        
        col1 = split.row(align=True)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'primecolr')
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'primealph')
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'secndcolr')
        col2.prop(bpy.data.scenes['Blender Data'].custom_props, 'secndalph')
        


# Panel for displaying heightfields in 2D mode
class HeightfieldToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel7"          # Not sure if needed
    bl_label = "Heightfield display"    # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Display"        # Label of the tool tab. If already exists, panel will be merged into that tab
    bl_options = {"DEFAULT_CLOSED"}

    # Draw the buttons themselves
    def draw(self, context):
        layout = self.layout
        
        row = layout.row(align=False)
        row.label(text='In 2D mode, display the data as a heightfield')
        row.operator("helpheight.button", icon='QUESTION', text='')         
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'ScaleType', text='')
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'scaleheight')
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'hshadingmode', text='')
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'use_heightfields')

        
# File browser for the display settings file
class DisplayFileBrowserButton(Operator, ImportHelper):
    bl_idname = 'displayfilebrowser.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open file'                     # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='File containing all the display settings used' # Set the tooltip
    
    filter_glob = StringProperty(default='*.txt', options={'HIDDEN'})
 
    # What the button actually does
    def execute(self, context):
        # Set the value stored in the GUI string - use only the filename
        bpy.data.scenes['Blender Data'].custom_props.display_filename = os.path.basename(self.filepath)
        # Use a global variable to hold the full path to the file. Not really necessary since we'll be working in this same 
        # directory anyway, but useful in general
        bpy.data.scenes['Blender Data'].custom_props.display_filepath = self.filepath
        return {"FINISHED"} 


# Help and changes panel
class HelpToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel8"          # Not sure if needed
    bl_label = "Help and changes"       # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Display"        # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        split=layout.split()
        #row = layout.row(align=True)
        col1 = split.column(align=True)
        col1.operator('apply.alpha_changes', text='Apply all changes')
        
        split=layout.split()
        
        row = split.row(align=True)
        row.operator('save.displayfile', text='Save')
        row.operator('load.displayfile', text='Load')
        
        row2 = split.row(align=True)
        row2.prop(bpy.data.scenes['Blender Data'].custom_props, 'display_filename')
        row2.operator('displayfilebrowser.button', icon='FILE_FOLDER', text='')
                
        split = layout.split()
        col1 = split.column(align=True)
        col1.operator('watch.tutorial', text='Watch tutorials')
        col1.operator('read.manual', text='Read manual')



# PART FIVE - REGISTRATION
         
# Register the panels and properties so they can be used        
def register():
    bpy.utils.register_class(CustomPropertyGroup)
    # Enable the custom property group class in the scene context
    bpy.types.Scene.custom_props = bpy.props.PointerProperty(type=CustomPropertyGroup)
    bpy.utils.register_class(MainDisplayToolShelf)
    bpy.utils.register_class(LoadDataToolShelf) 
    bpy.utils.register_class(HelpFileBrowserButton)
    bpy.utils.register_class(HelpLoadingButton)
    bpy.utils.register_class(HelpAdvancedFilesButton)
    bpy.utils.register_class(HelpVelocityMapButton)
    bpy.utils.register_class(HelpMultiVolumeButton)
    bpy.utils.register_class(HelpAdvancedDisplayButton)
    bpy.utils.register_class(HelpHeightButton)
    bpy.utils.register_class(FileBrowserButton)
    bpy.utils.register_class(GetCutButton)
    bpy.utils.register_class(MainLoadButton)
    bpy.utils.register_class(SecondLoadButton)
    bpy.utils.register_class(AutoImportButton)
    bpy.utils.register_class(QuickPreviewButton)
    bpy.utils.register_class(AdvancedToolShelf)
    bpy.utils.register_class(VelocityMapToolShelf)
    bpy.utils.register_class(MultiVolumeToolShelf)
    bpy.utils.register_class(AdvancedDisplayToolShelf)
    bpy.utils.register_class(HeightfieldToolShelf)
    bpy.utils.register_class(SecondFileBrowserButton)
    bpy.utils.register_class(GetSecondCutButton)
    bpy.utils.register_class(ApplyChangesButton)
    bpy.utils.register_class(HelpToolShelf)
    bpy.utils.register_class(TutorialButton)
    bpy.utils.register_class(ManualButton)
    bpy.utils.register_class(ApplyVmapsButton)
    bpy.utils.register_class(DisplayFileBrowserButton)
    bpy.utils.register_class(SaveDisplayFileButton)
    bpy.utils.register_class(LoadDisplayFileButton)
    
    exec(bpy.data.texts['DisplaySetup.py'].as_string())
    
# If we want to disable the script we need to unregister stuff
def unregister():
    # Delete the custom property pointer
    del bpy.types.Scene.custom_props 
    # Now we can continue to unregister classes normally
    bpy.utils.unregister_class(CustomPropertyGroup)
    bpy.utils.unregister_class(MainDisplayToolShelf)
    bpy.utils.unregister_class(LoadDataToolShelf) 
    bpy.utils.unregister_class(HelpFileBrowserButton)
    bpy.utils.unregister_class(HelpLoadingButton)
    bpy.utils.unregister_class(HelpAdvancedFilesButton)
    bpy.utils.unregister_class(HelpVelocityMapButton)
    bpy.utils.unregister_class(HelpMultiVolumeButton)
    bpy.utils.unregister_class(HelpAdvancedDisplayButton)
    bpy.utils.unregister_class(HelpHeightButton)
    bpy.utils.unregister_class(FileBrowserButton)
    bpy.utils.unregister_class(GetCutButton)
    bpy.utils.unregister_class(MainLoadButton)
    bpy.utils.unregister_class(SecondLoadButton)
    bpy.utils.unregister_class(AutoImportButton)
    bpy.utils.unregister_class(QuickPreviewButton)
    bpy.utils.unregister_class(AdvancedToolShelf)
    bpy.utils.unregister_class(AdvancedDisplayToolShelf)
    bpy.utils.unregister_class(VelocityMapToolShelf)
    bpy.utils.unregister_class(MultiVolumeToolShelf)
    bpy.utils.unregister_class(HeightfieldToolShelf)
    bpy.utils.unregister_class(SecondFileBrowserButton)
    bpy.utils.unregister_class(GetSecondCutButton)
    bpy.utils.unregister_class(ApplyChangesButton)
    bpy.utils.unregister_class(HelpToolShelf)
    bpy.utils.unregister_class(TutorialButton)
    bpy.utils.unregister_class(ManualButton)
    bpy.utils.unregister_class(ApplyVmapsButton)
    bpy.utils.unregister_class(DisplayFileBrowserButton)
    bpy.utils.unregister_class(SaveDisplayFileButton)
    bpy.utils.unregister_class(LoadDisplayFileButton)



# PART SIX - EXECUTION AND ESSENTIAL NOTES

# Main code to run the script
# NOTE 1 : Normally, when running a single script, we could enclose all the default parameters below in an "in __main__" loop.
# However, all of the GUI scripts are called by the MainSetup script. The structure below ensure that we can run MainSetup 
# directly (when the auto run is disabled) or automatically. If we use the standard structure, we get warnings/errors about 
# register already being called.

# NOTE 2 : Properties which have update functions are NOT set below but by their default parameters where are set when 
# declaring the variables. Otherwise we risk calling update functions which the file is not yet set up to process properly.

# NOTE 3 : Setting the values explicitly like this means the user values are overridden. Therefore the values below have been
# replaced by setting the default value when declaring the variable instead. This means the user's values will be preserved 
# when they save the .blend file. This section is preserved as comments for the sake of it.

# NOTE 4 : The "draw" subroutines are run continuously, or at least whenever the screen changes in any way (such as moving 
# the mouse). So print statements in there will produce continuous output.

# NOTE 5 : The data value sliders and the checkboxes used to have update functions to check the values set were valid. These
# have been removed as in principle all data values should be acceptable : if min > max, that just means reverse the colour
# scheme; if -ve when using logarithms, values are translated linearly.

#if __name__ == '__main__':
# Load all the stuff we need
register()
       
# Leave this commented unless something needs to be changed
#unregister()  
