# Scripts that are intended for expert users and diagnosing problems. These are not always as well tested as the others !

# Script executed by : MainSetup.py

# CONTENTS
# 0 - PRELIMINARIES
# 1 - MAIN BUTTON OPERATIONS
# 2 - UPDATE FUNCTIONS
# 3 - CUSTOM PROPERTIES
# 4 - DRAW THE GUI
# 5 - REGISTRATION AND EXECUTION

import bpy
import warnings
import os
import webbrowser
import ast
import imp

# Internal module imported as a function
import PopUpError
imp.reload(PopUpError)
from PopUpError import popup
from PopUpError import popupinfo

# Suppress the stupid message about DAG zero
warnings.filterwarnings("ignore", message="DAG zero")

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)



# PART ONE - MAIN BUTTONS AND THEIR FUNCTIONALITY

# Help button for the Views section
class HelpModalViewsButton(bpy.types.Operator):
    bl_idname = 'helpmodal.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'View Controls.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Developer')
        helpfile = os.path.join(helpdir, helpfilename)
                
        # OS-independent way to open a text file   
        webbrowser.open('file://'+helpfile)
   
        return {"FINISHED"}
    
    
# Help button for the Restore Defaults section
class HelpRestoreDefaultsButton(bpy.types.Operator):
    bl_idname = 'helprestore.button'  # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Restore Defaults.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Developer')
        helpfile = os.path.join(helpdir, helpfilename)
                
        # OS-independent way to open a text file   
        webbrowser.open('file://'+helpfile)
   
        return {"FINISHED"}


# Help button for the Selection Control section
class HelpSelectionButton(bpy.types.Operator):
    bl_idname = 'helpselect.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Selection Controls.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Developer')
        helpfile = os.path.join(helpdir, helpfilename)
                
        # OS-independent way to open a text file   
        webbrowser.open('file://'+helpfile)
   
        return {"FINISHED"} 
    
    
# Help button for the Contour controls section
class HelpContourControlsButton(bpy.types.Operator):
    bl_idname = 'helpcontour.button'  # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Contour Controls.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Developer')
        helpfile = os.path.join(helpdir, helpfilename)
                
        # OS-independent way to open a text file   
        webbrowser.open('file://'+helpfile)
   
        return {"FINISHED"}    


# Help button for the Deletion controls section
class HelpDeletionControlsButton(bpy.types.Operator):
    bl_idname = 'helpdelete.button'   # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Deletion Controls.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Developer')
        helpfile = os.path.join(helpdir, helpfilename)
                
        # OS-independent way to open a text file   
        webbrowser.open('file://'+helpfile)
   
        return {"FINISHED"}


# Help button for the Creation section
class HelpCreateButton(bpy.types.Operator):
    bl_idname = 'helpcreate.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'        # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Creation Controls.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Developer')
        helpfile = os.path.join(helpdir, helpfilename)
                
        # OS-independent way to open a text file   
        webbrowser.open('file://'+helpfile)
   
        return {"FINISHED"}
    
    
# Button to show all layers
class ShowAllLayersButton(bpy.types.Operator):
    bl_idname = 'showall.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Show all layers'     # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='If Auto Views disabled, show all layers. WARNING : may be very slow in textured mode !' # Set the tooltip
    
    def execute(self, context):
        viewlayers = [True]*20        
        bpy.context.scene.layers = viewlayers
   
        return {"FINISHED"}    
    
    
# Button to show header (layer manager)
class ShowHeaderButton(bpy.types.Operator):
    bl_idname = 'showhead.button'       # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Show layer manager'     # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Toggle the display of the header, which includes the layer manager for controlling visibility' # Set the tooltip
    
    def execute(self, context):        
        bpy.ops.screen.header()
   
        return {"FINISHED"}  
    
    
# Button to restore the default tabs
class RestoreTabsButton(bpy.types.Operator):
    bl_idname = 'restoretabs.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Restore tabs'           # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Restore the default Blender tabs available in this tool shelf, in addition to the FRELLED ones' # Set the tooltip
    
    def execute(self, context):       
        DP = bpy.data.scenes['Blender Data'].develop_props
        
        if DP.modrun == False:
            bpy.ops.script.reload()
            
        if DP.modrun == True:
            popup('Cannot restore tabs while the operator is running, please disable', 'Modal operator running !')
            print('A hardcoded limit of Blender is that restoring tabs (script.reload) requires no active modal operators. Please disable this using the toggle, then re-enable after restoring the tabs.')
   
        return {"FINISHED"}
    
    
# Button to only show FRELLED tabs
class OnlyFRELLEDTabsButton(bpy.types.Operator):
    bl_idname = 'onlyfrelledtabs.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Restore FRELLED tabs'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Remove the default tabs in this tool shelf, leaving only the FRELLED ones' # Set the tooltip
    
    def execute(self, context):       
        # Remove existing tabs from the tool shelf
        from bpy.utils import unregister_class

        gpclasses = [c for c in dir(bpy.types) if c.startswith("VIEW3D_PT_tools")]

        for c in gpclasses:
            cls = getattr(bpy.types, c)
            unregister_class(cls)
            
        return {"FINISHED"}          
    
     
# Button to reveal all hidden objects
class RevealAllObsButton(bpy.types.Operator):
    bl_idname = 'revealeverything.button'  # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Reveal all objects'        # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Set all objects in the file (not just the scene) to be visible, though not necessarily selectable. May be slow in textured mode' # Set the tooltip
    
    def execute(self, context):
        # First generate a list of the visibilities and selectabilities for all objects in the entire file. This can be used 
        # in other parts of the script to restore the visibilities to their previous state (see below)
        exec(bpy.data.texts['GetAllVisStatus.py'].as_string())
        
        # Now we simply set everything to be visible        
        for ob in bpy.data.objects:
            ob.hide = False
            ob.hide_render = False
   
        return {"FINISHED"} 
    
    
# Button to restore the saved visbility status of all objects
class RestoreObsVisButton(bpy.types.Operator):
    bl_idname = 'restoreobsvis.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Restore all objects'      # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Restores the visibility of all objects in the file. Uses a list generated by the "Reveal all" or "Make all selectable" buttons' # Set the tooltip
    
    def execute(self, context):     
        exec(bpy.data.texts['RestoreObsVisButton.py'].as_string())
        return {"FINISHED"}            


# Button to make all objects selectable
class MakeAllSelectableButton(bpy.types.Operator):
    bl_idname = 'selectableobs.button'         # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Make all objects selectable'   # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Makes all object in the file selectable, both in the GUI and to Python scripts' # Set the tooltip
    
    def execute(self, context):        
        # First generate a list of the visibilities and selectabilities for all objects in the entire file. This can be used 
        # in other parts of the script (as above, see below)
        exec(bpy.data.texts['GetAllVisStatus.py'].as_string())
        
        # Now we simply set everything to be selectable        
        for ob in bpy.data.objects:
            ob.hide_select = False      
   
        return {"FINISHED"}  
    
    
# Button to give all objects their correct selectable status
class RestoreSelectableButton(bpy.types.Operator):
    bl_idname = 'restoreselect.button'                             # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Restore the selectable status of all objects'      # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Restores the selectability of all objects in the file. Uses a list generated by the "Reveal all" or "Make all selectable" buttons' # Set the tooltip
    
    def execute(self, context):  
        exec(bpy.data.texts['RestoreSelectableButton.py'].as_string())  
        return {"FINISHED"}        


# Button to check the existence of individual objects and retrieve them
class GetSpecifiedObjectButton(bpy.types.Operator):
    bl_idname = 'getnamedob.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Get named object'      # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get the object named in the text box, if it exists, for manipulation with the other buttons' # Set the tooltip
    
    def execute(self, context):  
        exec(bpy.data.texts['GetSpecifiedObjectButton.py'].as_string())                
        return {"FINISHED"}


# Button to delete an individual object
class KillSelectedsObjectButton(bpy.types.Operator):
    bl_idname = 'killselectedobs.button'       # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Kill selected objects'         # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Deletes the currently selected objects and all associated materials and textures. Objects must actually be visible in the 3D viewport for this to work !' # Set the tooltip
    
    def execute(self, context):                
        exec(bpy.data.texts['KillSelectedsObjectButton.py'].as_string())                         
        return {"FINISHED"}


# Button to remove blanks
class RemoveBlanksButton(bpy.types.Operator):
    bl_idname = 'removeblanks.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Remove blanks'           # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Remove the plane meshes used for displaying the images, including materials and textures. All other objects are unaffected' # Set the tooltip
    
    def execute(self, context):
        if bpy.data.scenes['Blender Data'].develop_props.remblanks == True:
            exec(bpy.data.texts['RemoveBlanks.py'].as_string())
        if bpy.data.scenes['Blender Data'].develop_props.remblanks == False:
            popup('The "FITS" toggle must be enabled to remove the FITS data !', 'Safety warning !')
            print('Safety first ! You need to enabled the "FITS" toggle button to remove the FITS data')
        
        return {"FINISHED"}


# Button to remove all user-created stuff (regions, cameras etc.), leaving the basics intact
class RemoveAccessoriesButton(bpy.types.Operator):
    bl_idname = 'removeothers.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Remove others'           # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Remove all user-created regions and everything associated with them (maps, cameras, etc.), leaving the basic components of the file intact' # Set the tooltip
    
    def execute(self, context):
        exec(bpy.data.texts['RemoveAccessoriesButton.py'].as_string())           
        return {"FINISHED"}  


# Button to remove EVERYTHING
class NukeTheFileButton(bpy.types.Operator):
    bl_idname = 'killemall.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Remove others'        # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='I say we take off and nuke the site from orbit !' # Set the tooltip
    
    def execute(self, context):
        DP = bpy.data.scenes['Blender Data'].develop_props
        if DP.remblanks == True and DP.remothers == True and DP.remeveryt == True:
            exec(bpy.data.texts['KillEmAll.py'].as_string())
        else:
            popup('Must enable all three toggles to delete everything !!', 'Safety warning !')
            print('The nuclear option is dangerous ! You need to enable all three toggle buttons for this to work.')
               
        return {"FINISHED"}


# Button to create blanks
class CreateBlanksButton(bpy.types.Operator):
    bl_idname = 'makeblanks.button'        # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Create blanks'             # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Create the specified number of image blanks (x6 total : 2 sets of images for 3 projections) in 3D mode, or in 2D mode create the single necessary blank per projection' # Set the tooltip
    
    def execute(self, context): 
        # Simplify syntax
        DP = bpy.data.scenes['Blender Data'].develop_props 
        
        # First check if the combination of the number of blanks and the override setting are compatible. If they're not, 
        # explain to the user and do nothing else
        if DP.nblanks >= 1000 and DP.allplanes == False:
            popup('Must acitvate the override toggle to create large numbers of blanks', 'Override disabled !')
            print('Creating blanks scales nonlinearly with number. 500 may take 2 minutes, but 1500 may take ~30 minutes. For this reason, the "Override" toggle must be activated if creating more than 1000 blanks.')
        # If the override toggle is activate regardless of number, or if the number is small, proceeed with creating blanks
        if DP.allplanes == True or DP.nblanks < 1000:
            exec(bpy.data.texts['CreateBlanks_basic.py'].as_string())            
   
        return {"FINISHED"}  


# Operation for the master objects file selector button (the folder icon we use to open the file browser)
class MasterFileBrowserButton(Operator, ImportHelper):
    bl_idname = 'mfilebrowser.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open file'               # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Select the master file containing the missing components' # Set the tooltip
    
    # Special filter property so the user will only see .blend files (they can manually disable this in the GUI)
    filter_glob = StringProperty(default='*.blend', options={'HIDDEN'})
 
    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        CP = bpy.data.scenes['Blender Data'].custom_props
        DP = bpy.data.scenes['Blender Data'].develop_props
        
        # Make sure we're in the right directory
        os.chdir(blenddir)
        
        # Temporarily disable the modal views script
        CP.use_modal_views = False
        
        # Set the value stored in the GUI string - use only the filename
        DP.masterfile = os.path.basename(self.filepath)
        # Use a global variable to hold the full path to the file. Not really necessary since we'll be working in this same 
        # directory anyway, but useful in general
        DP.fullmasterfile = self.filepath 
               
        # Re-enable the modal views script
        CP.use_modal_views = True
    
        return {"FINISHED"}


# Append button
class AppendButton(bpy.types.Operator):
    bl_idname = 'append.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Append missing'    # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Append essential components from the specified file' # Set the tooltip
    
    def execute(self, context):
        exec(bpy.data.texts['AppendButton.py'].as_string())    
        return {"FINISHED"}


# Button to restore the default properties
class RestoreDefaultsButton(bpy.types.Operator):
    bl_idname = 'restoredefaults.button'       # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Restore default menu properties'         # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Restores the default values set by the selected internal menus, including those properties not visible in the GUI' # Set the tooltip
    
    def execute(self, context):                
        exec(bpy.data.texts['RestoreDefaultProperties.py'].as_string())                         
        return {"FINISHED"}
    

# SPECIAL. Operator to prevent deleting protected objects via the keyboard (all the ones in CheckRegionName.py)   
class PreventDeleteOperator(bpy.types.Operator):
    bl_idname = "object.prevent_delete"
    bl_label = "Prevent Deletion"

    def execute(self, context):
        # List of protected object names
        protected_objects = ['Region', '_', 'Renzogram', 'Map', 'RGB', 'Contours', 'Empty', '3D', '2D', 'XY', 'XZ', 'ZY', 'SpecialCubes', 'Image', 'heightfield']
        
        # Check if any selected objects are protected
        for obj in context.selected_objects:
            for protected_name in protected_objects:
                if protected_name in obj.name:
                    print('Deleting objects via the keyboard is DISABLED. Please use the FRELLED GUI instead.')
                    return {'CANCELLED'}
        
        # If no protected objects, proceed with deletion
        bpy.ops.object.delete(use_global=False)
        return {'FINISHED'}



# PART TWO - UPDATE FUNCTIONS, CALLED BY VALUE SLIDERS AND TOGGLE BUTTONS

# Set the object status (visibility, selectability, active) depending on the toggle buttons
def setobsstatus_func(self, context): 
     exec(bpy.data.texts['SetObsStatus_func.py'].as_string()) 
            

# Set what happens when the modal toggle button is pressed
def modaltoggle_func(self, context):   
    # If the toggle is set to False, there's no need to do anything. The modal operator script itself checks for this and 
    # stops running in that case
    # If the toggle is set to True, re-run the modal operator script
    if bpy.data.scenes['Blender Data'].develop_props.modrun == True:
        text = bpy.data.texts['ModalViews.py']
        ctx = bpy.context.copy()
        ctx['edit_text'] = text
        bpy.ops.text.run_script(ctx)     



# PART THREE - CUSTOM PROPERTIES

# Define the properties for our custom buttons and parameters. Will be assigned the prefix develop_props, see the register 
# subroutine below. Note the "Auto Views" toggle button is the CP.use_modal_views, hence not set within this script
class DeveloperPropertyGroup(bpy.types.PropertyGroup):
    # Name of the object for individual manipulation
    object_name = bpy.props.StringProperty(name='', default='Object name', description='Specify the name of the object to manipulate (or None)')

    # Toggle for individual object visibility
    obvis = bpy.props.BoolProperty(name='Visible', description='Toggle whether the object can be seen in the viewport and rendering', default=False, update=setobsstatus_func)

    # Toggle for individual object selectability
    obsel = bpy.props.BoolProperty(name='Selectable', description='Toggle whether the object can be selected', default=False, update=setobsstatus_func)

    # Toggle for individual object selected
    obstd = bpy.props.BoolProperty(name='Selected', description='Toggle whether the object is selected', default=False, update=setobsstatus_func)

    # Toggle for individual object being active
    obact = bpy.props.BoolProperty(name='Active', description='Toggle whether the object is the active object in the current scene', default=False, update=setobsstatus_func)

    # Toggle for modal view script running
    modrun = bpy.props.BoolProperty(name='Modal Ops', description='Toggle whether modal view operator that runs the ThreeDViewAuto script is running', default=True, update=modaltoggle_func)
   
    # Toggle for using a vertex limit for contours and surfaces
    contlimit = bpy.props.BoolProperty(name='Vertex limit', description='Toggle whether contours and surfaces should have a vertex limit to prevent slowdown and memory problems', default=True)
   
    # Maximum number of vertices allowed when creating contours and surfaces   
    contnvert = bpy.props.IntProperty(name='', min=0, max=1000000000, step=1, default=500000, description='Maximum number of vertices allowed in individual contours/surfaces, if the toggle is enabled')
   
    # Toggles for deleting different components, as a safety measure
    remblanks = bpy.props.BoolProperty(name='Blanks', description='Toggle whether image planes will be deleted when using the relavent button', default=False)
    remothers = bpy.props.BoolProperty(name='Others', description='Toggle whether user-created stuff will be deleted when using the relavent button', default=False)   
    remeveryt = bpy.props.BoolProperty(name='Nuclear', description='Toggle whether everything in the file will be deleted when using the relavent button', default=False)

    # Number of blank image planes to create
    nblanks = bpy.props.IntProperty(name='', min=10, max=1000000, step=1, default=500, description='Number of image planes to create along each axis')

    # Toggle to allow large numbers of image planes
    allplanes = bpy.props.BoolProperty(name='Override', description='Toggle to allow creating more than 1000 image planes, as this can be very slow', default=False)

    # Short form of the master file
    masterfile = bpy.props.StringProperty(name='', default='*.blend', description='Specify master ".blend" file to import essential components from')
    
    # The GUI shows only the filename. The full file name includes the directory (not shown anywhere in the GUI)
    fullmasterfile = bpy.props.StringProperty(name='', default='')
    
    # Toggles for restoring the default parameters for the different tabs
    restoredisplay = bpy.props.BoolProperty(name='Display', description='Main display tab', default=False)
    restoreanalyss = bpy.props.BoolProperty(name='Analysis', description='Analysis tab', default=False)
    restoredfigure = bpy.props.BoolProperty(name='Figures', description='Figures tab', default=False)
    restoredevelop = bpy.props.BoolProperty(name='Developer', description='Developer tab', default=False)
    
    # Not visible in the GUI - suppresses a warning message in WhereAmI when resetting the properties
    nowarn = bpy.props.BoolProperty(name='', description='Suppress FITS file warning', default=False)



# PART FOUR - DRAW THE GUI ITSELF    
    
# Display section panel
class ModalViewsToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel40"         # Not sure if needed
    bl_label = "Auto view control"  	# Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Developer"      # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        # Add an extra label
        row = layout.row(align=False)
        row.label(text='Automatic layer display control')
        row.operator("helpmodal.button", icon='QUESTION', text='')
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'modrun', toggle=True)
        col1.prop(bpy.data.scenes['Blender Data'].custom_props, 'use_modal_views', toggle=True)
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.operator('showhead.button', text='Show/hide header')
        col1.operator('showall.button', text='Show all layers')
        
        layout.row().separator()
        split = layout.split()
        col1 = split.row()   
        col1.label(text='Control tabs visible in the tool shelf')

        split = layout.split()
        col1 = split.row(align=False)       
        col1.operator('restoretabs.button', text='Show all Blender tabs')     
        col1.operator('onlyfrelledtabs.button', text='Show only FRELLED tabs')
        
     
# Selection control panel
class SelectionControlToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel41"         # Not sure if needed
    bl_label = "Selection controls"  	# Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Developer"      # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        # Add an extra label
        row = layout.row(align=False)
        row.label(text='Set which objects are visible and/or selectable')
        row.operator("helpselect.button", icon='QUESTION', text='')
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.label(text='Make all visible :')
        col1.operator('revealeverything.button', text='Reveal all')
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.label(text='Correct visbilities :')
        col1.operator('restoreobsvis.button', text='Restore visibilities')     
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.label(text='All selectable :')
        col1.operator('selectableobs.button', text='Make all selectable')            

        split = layout.split()
        col1 = split.row(align=False)
        col1.label(text='Correct selectable :')
        col1.operator('restoreselect.button', text='Restore selectability')    
        
        layout.row().separator()
        split = layout.split()
        col1 = split.row()   
        col1.label(text='Individual object manipulation')
        
        split = layout.split()
        col2 = split.row(align=False)
        scale_col2 = col2.row()
        scale_col2.scale_x = 0.5
        scale_col2.operator('getnamedob.button', text='Get object')  
        col2.prop(bpy.data.scenes['Blender Data'].develop_props, 'object_name')   
        
        col3 = layout.row(align=True)
        col3.prop(bpy.data.scenes['Blender Data'].develop_props, 'obvis', toggle=True)         
        col3.prop(bpy.data.scenes['Blender Data'].develop_props, 'obsel', toggle=True)                
        col3.prop(bpy.data.scenes['Blender Data'].develop_props, 'obstd', toggle=True)
        col3.prop(bpy.data.scenes['Blender Data'].develop_props, 'obact', toggle=True)
        col3.operator('killselectedobs.button', text='Delete')


# Contour control panel
class ContourControlToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel42"         # Not sure if needed
    bl_label = "Contour controls"  	# Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Developer"      # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        # Add an extra label
        row = layout.row(align=False)
        row.label(text='Set limits on the number of vertices in contours and surfaces')
        row.operator("helpcontour.button", icon='QUESTION', text='')
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'contlimit', toggle=True)
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'contnvert')
 

# Deletion control panel
class DeletionControlToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel43"         # Not sure if needed
    bl_label = "Deletion controls"  	# Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Developer"      # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        # Add an extra label
        row = layout.row(align=False)
        row.label(text='Delete different components from the file')
        row.operator("helpdelete.button", icon='QUESTION', text='')
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.operator('removeblanks.button', text='Remove FITS images')
        col1.operator('removeothers.button', text='Remove other stuff')
        
        split = layout.split()
        col1 = split.row(align=True)
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'remblanks', toggle=True)
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'remothers', toggle=True)  
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'remeveryt', toggle=True)
        
        col1 = split.row(align=False)
        col1.operator('killemall.button', text='Kill \'em all')


# Creation section panel
class CreateStuffToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel44"         # Not sure if needed
    bl_label = "Volumetric setup"  	    # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Developer"      # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):   
        dosmethingcool = True
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        # Add an extra label
        row = layout.row(align=False)
        row.label(text='Create image blanks')
        row.operator("helpcreate.button", icon='QUESTION', text='')   
        
        split = layout.split()
        col1 = split.row(align=True)
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'nblanks')
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'allplanes', toggle=True)
        col1.operator('makeblanks.button', text='Create blanks')
        
        row = layout.row(align=False)
        row.label(text='Append other essential missing components')
        
        split = layout.split()

        # Start a new row. Align=True means that all buttons created on this row will be in contact with each other.
        col1 = split.row(align=True)
        # Add the box showing the custom string, i.e. the filename
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'masterfile')
        # Add the file loading button. First parameter refers to bl_idname in the the above Classes
        col1.operator("mfilebrowser.button", icon='FILE_FOLDER', text='')
        
        col2 = split.row(align=False)
        col2.operator('append.button', text='Append')
        

# Restore defaults panel
class RestoreDefaultsToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel45"         # Not sure if needed
    bl_label = "Restore default values" # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Developer"      # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        # Add an extra label
        row = layout.row(align=False)
        row.label(text='Restore default values for selected menus')               
        row.operator("helprestore.button", icon='QUESTION', text='') 
        
        split = layout.split()
        col1 = split.row(align=True)   
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'restoredisplay', toggle=True)
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'restoreanalyss', toggle=True)     
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'restoredfigure', toggle=True)     
        col1.prop(bpy.data.scenes['Blender Data'].develop_props, 'restoredevelop', toggle=True)
        
        split = layout.split()
        col2 = split.row(align=False)
        col2.label(text='Restore menu defaults')
        col2.operator('restoredefaults.button', text='Restore selected')
              
              
              
# PART FIVE - REGISTRATION
    
# Register the panels and properties so they can be used        
def register():
    bpy.utils.register_class(DeveloperPropertyGroup)
    # Enable the custom property group class in the scene context
    bpy.types.Scene.develop_props = bpy.props.PointerProperty(type=DeveloperPropertyGroup)
    bpy.utils.register_class(ModalViewsToolShelf)
    bpy.utils.register_class(HelpModalViewsButton)
    bpy.utils.register_class(SelectionControlToolShelf)
    bpy.utils.register_class(HelpSelectionButton)
    bpy.utils.register_class(ShowAllLayersButton)
    bpy.utils.register_class(ShowHeaderButton)
    bpy.utils.register_class(RevealAllObsButton)
    bpy.utils.register_class(RestoreObsVisButton)
    bpy.utils.register_class(MakeAllSelectableButton)
    bpy.utils.register_class(RestoreSelectableButton)
    bpy.utils.register_class(GetSpecifiedObjectButton)
    bpy.utils.register_class(KillSelectedsObjectButton)
    bpy.utils.register_class(HelpContourControlsButton)
    bpy.utils.register_class(ContourControlToolShelf)
    bpy.utils.register_class(DeletionControlToolShelf)
    bpy.utils.register_class(RestoreTabsButton)
    bpy.utils.register_class(OnlyFRELLEDTabsButton)
    bpy.utils.register_class(HelpDeletionControlsButton)
    bpy.utils.register_class(RemoveBlanksButton)
    bpy.utils.register_class(RemoveAccessoriesButton)
    bpy.utils.register_class(NukeTheFileButton)
    bpy.utils.register_class(HelpCreateButton)
    bpy.utils.register_class(CreateBlanksButton)
    bpy.utils.register_class(MasterFileBrowserButton)
    bpy.utils.register_class(AppendButton)
    bpy.utils.register_class(CreateStuffToolShelf)
    bpy.utils.register_class(RestoreDefaultsToolShelf)
    bpy.utils.register_class(HelpRestoreDefaultsButton)
    bpy.utils.register_class(RestoreDefaultsButton)
    bpy.utils.register_class(PreventDeleteOperator)

    # Also keys which use the default delete operator to use the custom operator that prevents deleting protected objects
    keymap = bpy.context.window_manager.keyconfigs.active.keymaps['Object Mode']
    for keymap_item in keymap.keymap_items:
        if keymap_item.idname == 'object.delete':
            keymap_item.idname = 'object.prevent_delete'
       

def unregister():
    del bpy.types.Scene.develop_props 
    # Now we can continue to unregister classes normally
    bpy.utils.unregister_class(DeveloperPropertyGroup)
    bpy.utils.unregister_class(ModalViewsToolShelf)
    bpy.utils.unregister_class(HelpModalViewsButton)
    bpy.utils.unregister_class(SelectionControlToolShelf)
    bpy.utils.unregister_class(HelpSelectionButton)
    bpy.utils.unregister_class(ShowAllLayersButton)
    bpy.utils.unregister_class(ShowHeaderButton)
    bpy.utils.unregister_class(RevealAllObsButton)
    bpy.utils.unregister_class(RestoreObsVisButton)
    bpy.utils.unregister_class(MakeAllSelectableButton)
    bpy.utils.unregister_class(RestoreSelectableButton)
    bpy.utils.unregister_class(GetSpecifiedObjectButton)
    bpy.utils.unregister_class(KillSelectedsObjectButton)  
    bpy.utils.unregister_class(HelpContourControlsButton) 
    bpy.utils.unregister_class(ContourControlToolShelf) 
    bpy.utils.unregister_class(DeletionControlToolShelf)
    bpy.utils.unregister_class(RestoreTabsButton)
    bpy.utils.unregister_class(OnlyFRELLEDTabsButton)
    bpy.utils.unregister_class(HelpDeletionControlsButton)   
    bpy.utils.unregister_class(RemoveBlanksButton) 
    bpy.utils.unregister_class(RemoveAccessoriesButton) 
    bpy.utils.unregister_class(NukeTheFileButton)
    bpy.utils.unregister_class(HelpCreateButton) 
    bpy.utils.unregister_class(CreateBlanksButton)
    bpy.utils.unregister_class(MasterFileBrowserButton)
    bpy.utils.unregister_class(AppendButton)   
    bpy.utils.unregister_class(CreateStuffToolShelf)
    bpy.utils.unregister_class(RestoreDefaultsToolShelf)
    bpy.utils.unregister_class(HelpRestoreDefaultsButton)
    bpy.utils.unregister_class(RestoreDefaultsButton)
    bpy.utils.unregister_class(PreventDeleteOperator)
    
    # Restore standard operators to keys
    keymap = bpy.context.window_manager.keyconfigs.active.keymaps['Object Mode']
    for keymap_item in keymap.keymap_items:
        if keymap_item.idname == 'object.prevent_delete':
            keymap_item.idname = 'object.delete'     
    
register()
               
