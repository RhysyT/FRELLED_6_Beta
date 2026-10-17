# The analysis menu. As with the other tabs, Mmostly this just sets the GUI, with the majority of actual processing passed to
# other scripts. Some simple functions are included here though.

# Script executed by : MainSetup.py

# CONTENTS
# 0 - PRELIMINARIES
# 1 - MAIN BUTTON OPERATIONS
# 2 - UPDATE FUNCTIONS
# 3 - CUSTOM PROPERTIES
# 4 - DRAW THE GUI
# 5 - REGISTRATION
# 6 - EXECUTION AND ESSENTIAL NOTES



# PART ZERO - PRELIMANRY SETUP

import bpy
# These are needed for the file browswer button
from bpy_extras.io_utils import ImportHelper 
from bpy.types import Operator
from bpy.props import StringProperty
import os
import shutil
import sys
import subprocess
from astropy.io import fits as pyfits
from astropy.coordinates import SkyCoord
import astropy.units as u
import numpy
import datetime
import math
from math import modf
import webbrowser
import urllib.request
import PIL
from PIL import Image
import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from skimage import measure
import warnings
import mathutils
from mathutils import Vector as Vector
import imp
# These are required in SumFluxArbitrary.py, no idea why they have to be imported here, but they do
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Internal scripts imported as functions :
import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import FixObjectSize
imp.reload(FixObjectSize) 
from FixObjectSize import fixobsize

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions
from GetRegList import unselectedregions
from GetRegList import getallregions

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import PopUpError
imp.reload(PopUpError)
from PopUpError import popup
from PopUpError import popupinfo

import CheckRegionName
imp.reload(CheckRegionName)
from CheckRegionName import checkname

import GetViewMode
imp.reload(GetViewMode)
from GetViewMode import getviewtype

import ViewActiveCam
imp.reload(ViewActiveCam)
from ViewActiveCam import viewfromcamera

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import DecimalCoords
imp.reload(DecimalCoords)
from DecimalCoords import decmconvert

import GetWCSCoordType
imp.reload(GetWCSCoordType)
from GetWCSCoordType import getcoordsystype

import CreateMapOb
imp.reload(CreateMapOb) 
from CreateMapOb import createmapobject

import SafetyCheck
imp.reload(SafetyCheck) 
from SafetyCheck import safetycheck

import TestMiriad
imp.reload(TestMiriad) 
from TestMiriad import testmiriad

# Suppress the stupid message about DAG zero and blank keywords in FITS header
warnings.filterwarnings("ignore", message="DAG zero... not allowed to happen!")
warnings.filterwarnings("ignore", message="Invalid 'BLANK' keyword in header.")

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)



# PART ONE - BUTTON OPERATIONS

# Help button for the Files section
class HelpLoadingButton(bpy.types.Operator):
    bl_idname = 'helpanalysisfiles.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'               # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Files.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Analysis')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the Spectral Coordinates section
class HelpSpectralButton(bpy.types.Operator):
    bl_idname = 'helpspectral.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'          # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Spectral Coordinates.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Analysis')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the Navigation section
class HelpNavigateButton(bpy.types.Operator):
    bl_idname = 'helpnav.button'      # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Navigation.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Analysis')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the Region Setup section
class HelpMakeRegionsButton(bpy.types.Operator):
    bl_idname = 'helpmakereg.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'         # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Region Setup.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Analysis')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}


# Help button for the Region Mapping section
class HelpRegionMapButton(bpy.types.Operator):
    bl_idname = 'helpregmap.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'        # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Region Mapping.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Analysis')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}


# Help button for the Query section
class HelpQueryButton(bpy.types.Operator):
    bl_idname = 'helpquery.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Queries.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Analysis')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
    
    
# Help button for the Miriad section
class HelpMiriadButton(bpy.types.Operator):
    bl_idname = 'helpmir.button'      # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open help file'       # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Get basic help on this section' # Set the tooltip
    
    def execute(self, context):
        helpfilename = 'Miriad.txt'
        helpdir = os.path.join(blenddir, 'HelpFiles', 'Analysis')
        helpfile = os.path.join(helpdir, helpfilename)
          
        webbrowser.open('file://'+helpfile)

        return {"FINISHED"}
            

# File selector button for the main file used in the analysis operations
class AnalysisFileBrowserButton(Operator, ImportHelper):
    bl_idname = 'analysisfile.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open file'               # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Browse for FITS files used for the main analyis tasks. By default this is the same file used for display but they don\'t have to be the same !' # Set the tooltip
    
    # Special filter property so the user will only see FITS files (they can manually disable this in the GUI)
    filter_glob = StringProperty(default='*.fits;*.FITS;*.fit;*.FIT', options={'HIDDEN'})
 
    # What the button actually does
    def execute(self, context):
        # Make sure we're in the right directory
        os.chdir(blenddir)
        
        # Temporarily disable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False
        
        # Set the value stored in the GUI string - use only the filename
        bpy.data.scenes['Blender Data'].analysis_props.analysis_fits_file = os.path.basename(self.filepath)
        # Use a global variable to hold the full path to the file. Not really necessary since we'll be working in this same
        # directory anyway, but useful in general
        bpy.data.scenes['Blender Data'].analysis_props.analysis_fullfilename = self.filepath

        # Set the filecheck to be the Analysis file and run the fixing script. This checks for excessive HISTORY keywords in 
        # the FITS header and 4-axes arrays, warning the users to use a correction script if necessary        
        CP.filecheck = 'Analysis'
        exec(bpy.data.texts['CheckForCommonProblems.py'].as_string())
        
        # Re-enable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = True
            
        return {"FINISHED"}
    
    
# File selector button for the miriad "file" (actually a directory) used in certain operations
class MiriadFileBrowserButton(Operator, ImportHelper):
    bl_idname = 'miriadfile.button'    # Internal name, used by the button itself to access this function. Must contain a '.' for some reason
    bl_label = 'Open file'             # Used for labelling panels; not used for buttons (unless Text parameter not set), but has to be set
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Browse for Miriad files used for some specialist analyis tasks. This can be created on the fly if none exist' # Set the tooltip
    
    # Special filter property so the user will only see FITS files (they can manually disable this in the GUI)
    filter_glob = StringProperty(default='*.mir;*.MIR', options={'HIDDEN'})
 
    # What the button actually does
    def execute(self, context):
        # Make sure we're in the right directory
        os.chdir(blenddir)
        
        # Temporarily disable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False
        
        # Set the value stored in the GUI string - use only the filename
        bpy.data.scenes['Blender Data'].analysis_props.miriad_file = os.path.basename(self.filepath)
        # Use a global variable to hold the full path to the file. Not really necessary since we'll be working in this same 
        # directory anyway, but useful in general
        bpy.data.scenes['Blender Data'].analysis_props.miriad_fullfilename = self.filepath
        
        # Re-enable the modal views script
        bpy.data.scenes['Blender Data'].custom_props.use_modal_views = True    
        
        return {"FINISHED"}


# Set the rest frequency from a selection of common spectral lines
def restfq_update(self, context):
    exec(bpy.data.texts['RestFqUpdate.py'].as_string())
        
        
# Operation of the resolve name button
class ResolveNameButton(bpy.types.Operator):
    bl_idname = 'resolvename.button'       # Name of operator
    bl_label = 'Resolve name'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Try and get the sky coordinates from the name of a source' # Set the tooltip

    # What the button actually does
    def execute(self, context):       
        # Run the script to resolve the coordinates and set the GUI values
        exec(bpy.data.texts['ResolveNameButton.py'].as_string())                   
        return {"FINISHED"}



# PART TWO - UPDATE FUNCTIONS

# Convert back and forth between equatorial and galactic coordinate systems
def coordchange_func(self, context):
    # Just call the WhereAmI function. This uses the cursor coordinates to get the native WCS values, which it then converts
    # depending on the WCS selected in the GUI
    exec(bpy.data.texts['WhereAmI.py'].as_string())


# Converts the values in the decimal coordinate boxes to the sexigesimal entries
def dectosex_func(self, context):
    exec(bpy.data.texts['DecimalSexigesimal.py'].as_string())
    

# Converts the values in the sexigesimal coordinate boxes to the decimal entries    
def sextodec_func(self, context):
    exec(bpy.data.texts['SexigesimalDecimal.py'].as_string())
    
    
# Set pixel position buttons
def xpixpos_func(self, context):
    exec(bpy.data.texts['XPixPosFunc.py'].as_string())
    
def ypixpos_func(self, context):
    exec(bpy.data.texts['YPixPosFunc.py'].as_string())

def zpixpos_func(self, context):
    exec(bpy.data.texts['ZPixPosFunc.py'].as_string())


# Toggle the view between perspective and orthographic mode
def orthopersp_func(self, context):
    exec(bpy.data.texts['OrthoPerspButton.py'].as_string())


# Ensure that the user has requested sensible values for the maps and contours
def checkmaplimits(self, context):
    exec(bpy.data.texts['CheckMapLimits.py'].as_string())


# Setting a region the same size and at the same position as the whole cube:
def check_wholecube_func(self, context):
    if bpy.data.scenes['Blender Data'].analysis_props.region_shape == 'wholecube':
        bpy.data.scenes['Blender Data'].analysis_props.region_prefix = 'WholeCube'
        bpy.ops.centrecursor.button()


# Ensure that the map colours cannot be "solid" unless using contours, renzograms, or isosurfaces
def mapcolours_check(self, context):
    #Simplify syntax
    AP = bpy.data.scenes['Blender Data'].analysis_props
    
    if AP.map_type != 'fluxcont' and AP.map_type != 'renzo' and AP.map_type != 'iso' and AP.map_type != 'iso_seg' and AP.map_type != 'pfluxc':
        if AP.map_colours == 'solid':
            AP.map_colours = 'jet'
            
            print('"Solid" colour scheme gives a single uniform colour for all contours/surfaces.')
            print('This mode is not available for maps.')

            popup('Warning : can only use the "solid" colour scheme for integrated/peak flux contours, renzograms, and isosurfaces.', "Map value error !")


# Toggling the display of the FITS file. This function doesn't actually control the visibility, that's done by the modal
# views script by controlling the visible layers. Instead, this function provides some additional functionality for 2D mode.
# NOTE - this is an update function to a variable. The visibility of the layers is set in 3DAutoView by the value of the
# variable
def showfits_func(self, context):
    exec(bpy.data.texts['ShowFITSFunc.py'].as_string())    
                

# Hide the main axes. Most of the time the 3DAutoView script accounts for the toggle button status directly, except when
# using heightfields 
def hidemainaxes_func(self, context):
    exec(bpy.data.texts['HideMainAxesFunc.py'].as_string()) 


# Adjust the colour of selected regions, just for cosmetics
def setregcolour_func(self, context):
    # Simplify syntax
    AP = bpy.data.scenes['Blender Data'].analysis_props
       
    # Get a list of all regions
    allregions = getallregions()
    
    # Go through all the regions and change the material colour of any which are selected
    for regob in allregions:
        if regob.select == True:
            # Wireframe region materials have the same name as the object. Wireframe materials, unlike solids, always exist
            regobmat = bpy.data.materials.get(regob.name)
            regobmat.use_shadeless = True
            regobmat.diffuse_color = AP.region_colour
            
            # Try to get the corresponding solid object and if found, alter its material 
            solidname = regob.name.split('Wire')[0]+'Solid'
            regobmat = bpy.data.materials.get(solidname)
            # "Wholecube" objects do not have a solid material, so only try and alter the material if it exists
            if regobmat is not None:
                regobmat.use_shadeless = True
                regobmat.diffuse_color = AP.region_colour
                        

# Udpate the miriad file name when the user edits the text box
def miriadfile_func(self, context):
    # Simplify syntax
    AP = bpy.data.scenes['Blender Data'].analysis_props
    
    # Get the current directory (has been set when the user used the file browser button)
    miriaddir = os.path.dirname(AP.miriad_fullfilename)
    
    # Set the new full path
    AP.miriad_fullfilename = miriaddir+'\\'+AP.miriad_file
    

# Toggle transparency of any selected maps
def togglemaptransparency_func(self, context):
    exec(bpy.data.texts['MakeMap_Transparency.py'].as_string())
    
    
# Adjust thickness of selected contours
def setthick_func(self, context):
    exec(bpy.data.texts['MakeMap_UpdateThickness.py'].as_string())
    

# Set the scale of the text used for the axes and renzograms, for all selected regions
def fontscale_func(self, context):
    exec(bpy.data.texts['FontScaleFunc.py'].as_string())


# Rescale the axis labels for the whole cube
def axisrescale_func(self, context):
    exec(bpy.data.texts['RescaleAxesFunc.py'].as_string())
                    
                
                                                                                                                                              
# BUTTONS    
# Where am I button
class WhereAmIButton(bpy.types.Operator):
    bl_idname = 'whereami.button'              # Name of operator
    bl_label = 'Where am I button'             # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Find the current coordinates of the cursor'
    
    # What the button actually does
    def execute(self, context):
        # Call the obvious Where Am I script
        exec(bpy.data.texts['WhereAmI.py'].as_string())
                   
        # Also call the FindObjectDistance script to print out the angular separation between the cursor and all visible
        # selected objects
        exec(bpy.data.texts['FindObjectDistance.py'].as_string())
        
        return {"FINISHED"}
    
    
# Take me there button
class TakeMeThereButton(bpy.types.Operator):
    bl_idname = 'takemethere.button'              # Name of operator
    bl_label = 'Take me there button'             # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Set the cursor to the specified world coordinates (the exact position may be slightly different due to resolution effects). To go to a pixel postion, enter the values in the GUI above'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['TakeMeThere.py'].as_string())
        return {"FINISHED"}
    
    
# Centre cursor button
class CentreCursorButton(bpy.types.Operator):
    bl_idname = 'centrecursor.button'             # Name of operator
    bl_label = 'Centre cursor button'             # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Put the cursor at the centre of the cube. To centre the view on the cursor, do ALT+Home'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['CentreCursorButton.py'].as_string())       
        return {"FINISHED"}
    
    
# Peak cursor button
class PeakCursorButton(bpy.types.Operator):
    bl_idname = 'peakcursor.button'             # Name of operator
    bl_label = 'Peak cursor button'             # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Put the cursor at the location of the peak flux value along the line of sight (along the closest loaded major projection)'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['PeakCursorButton.py'].as_string())  
        return {"FINISHED"}
 
 
# Set XY view button
class ViewXYButton(bpy.types.Operator):
    bl_idname = 'viewxy.button'              # Name of operator
    bl_label = 'View XY button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='View the XY (typically RA-Dec) projection face on'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['ViewXYButton.py'].as_string())
        exec(bpy.data.texts['ViewXYButton.py'].as_string())               
        return {"FINISHED"}
    
    
# Set XZ view button
class ViewXZButton(bpy.types.Operator):
    bl_idname = 'viewxz.button'              # Name of operator
    bl_label = 'View XZ button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='View the XZ (typically RA-Vel) projection face on'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['ViewXZButton.py'].as_string())   
        exec(bpy.data.texts['ViewXZButton.py'].as_string())                            
        return {"FINISHED"}
    
    
# Set ZY view button
class ViewZYButton(bpy.types.Operator):
    bl_idname = 'viewzy.button'              # Name of operator
    bl_label = 'View ZY button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='View the ZY (typically Dec-Vel) projection face on'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['ViewZYButton.py'].as_string())
        exec(bpy.data.texts['ViewZYButton.py'].as_string())                           
        return {"FINISHED"}  
    
    
# Rename region button
class RenameRegionButton(bpy.types.Operator):
    bl_idname = 'renameregion.button'              # Name of operator
    bl_label = 'Rename region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Renames the selected region(s) using the new prefix. May change the count value as well !'
    
    # Note that in previous versions of the code this would not rename a region if it would mean having to alter the count.
    # This was found to be inconvenient and inconsistent, not least because the user might actually WANT to alter the count !
    # The old code has been removed but can still be found in beta versions <= 9.
    
    # What the button actually does
    def execute(self, context):        
        exec(bpy.data.texts['RenameRegionButton.py'].as_string())       
        return {"FINISHED"}
    
    
# Add region button. Actually creates two regions, one wireframe and one solid. Solid regions do not display correctly when 
# selected, so we use a wireframe region object both for selection AND wireframe display when required
class AddRegionButton(bpy.types.Operator):
    bl_idname = 'addregion.button'              # Name of operator
    bl_label = 'Add region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Add a new region using the specified prefix. Tries to use the counter value (except for 0) unless already taken, in which case automatically increases. Use special prefix "WholeCube" to create a region the same size as the data set'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['AddRegionButton.py'].as_string()) 	
        return {"FINISHED"}
    
    
# Delete region button. Deletes the selected regions and all their associated maps
class DeleteRegionButton(bpy.types.Operator):
    bl_idname = 'deleteregion.button'              # Name of operator
    bl_label = 'Delete region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Delete all SELECTED region(s) of the specified prefix and their associated maps. Take care that the region is actually selected and not just specified in the text field !'
    
    # What the button actually does
    def execute(self, context):        
        exec(bpy.data.texts['DeleteRegionButton.py'].as_string())   
        bpy.context.scene.update()
        
        # Regular scene update not working for this for some reason. Advancing the frame and rewinding seems to work though
        bpy.context.scene.frame_current = bpy.context.scene.frame_current + 1
        bpy.context.scene.frame_current = bpy.context.scene.frame_current -1           
        return {"FINISHED"}


# Import regions button
class ImportRegionButton(bpy.types.Operator):
    bl_idname = 'importregion.button'              # Name of operator
    bl_label = 'Import region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Imports regions from BlenderMask.txt or WCSMask.txt (uses BlenderMask if both exist). Existing regions will be ignored and new ones appended. To replace existing regions, select and delete them first'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['ImportRegionsButton.py'].as_string())
        # Re-enable printing the coordinates to the terminal
        bpy.data.scenes['Blender Data'].analysis_props.wcsprint = True 
        return {"FINISHED"}
        

# Export regions button
class ExportRegionButton(bpy.types.Operator):
    bl_idname = 'exportregion.button'              # Name of operator
    bl_label = 'Export region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Export regions to the files BlenderMask.txt and WCSMask.txt, which can then be imported into other FRELLED files. The WCS file functions as a basic catlogue. NOTE : THIS OPERATION OVERWRITES EXISTING FILES !'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['ExportRegionButton.py'].as_string()) 
        
        # Re-enable printing the coordinates to the terminal (not sure why, but this needs to be done here rather than in the
        # ExportRegionButton script)
        bpy.data.scenes['Blender Data'].analysis_props.wcsprint = True        
        return {"FINISHED"}
    
    
# Select regions button
class SelectRegionButton(bpy.types.Operator):
    bl_idname = 'selectregion.button'              # Name of operator
    bl_label = 'Select region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Select or unselect the specified region (use 0 in the counter for all). Selection can also be done interactively in the 3D window by right-clicking on a region. Shift+RMB will unselect. \'A\' key toggles selection of all objects'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['SelectRegionButton.py'].as_string())                                        
        return {"FINISHED"}
    
    
# Unselect regions button
class UnselectRegionButton(bpy.types.Operator):
    bl_idname = 'unselectregion.button'              # Name of operator
    bl_label = 'Unselect region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Unselect specified region. Use 0 in the counter to unselect all of the given prefix. Selection can also be done interactively in the 3D window by right-clicking on a region. Shift+RMB will unselect. \'A\' key toggles selection of all objects.'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['UnselectRegionButton.py'].as_string())                                                
        return {"FINISHED"}
    

# Display regions as wireframe button
class WireRegionButton(bpy.types.Operator):
    bl_idname = 'wireregion.button'              # Name of operator
    bl_label = 'Wire region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Display selected regions as wireframes, visible even if behind data'
    
    # What the button actually does
    def execute(self, context):
        regprefix = bpy.data.scenes['Blender Data'].analysis_props.region_prefix
        
        # Get the selected regions objects, which will be the wireframe version since the solid regions are unselectable
        selregs = selectedregions()
        for ob in selregs:
            if '_RegionWire' in ob.name:
                # Hide the corresponding solid region
                solidregionname = ob.name.split('Wire')[0]+'Solid'             
                bpy.data.objects[solidregionname].hide = True
                bpy.data.objects[solidregionname].hide_render = True
                # Make the wireframe object shown in X-ray mode
                ob.show_x_ray = True
                #ob.draw_type = 'WIRE'
                #ob.hide_render = True
                
                # Special case : for the case of WholeCube, also hide the wireframe version from renders. This ensures the
                # main axes will be visible (unless the user has used solid mode).
                if 'WholeCube' in ob.name:
                    ob.hide_render = True
                           
        return {"FINISHED"}
    
    
# Display regions as solid button
class SolidRegionButton(bpy.types.Operator):
    bl_idname = 'solidregion.button'              # Name of operator
    bl_label = 'Solid region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Display selected regions as opaque objects. Note that it may be hard to see the object outline if selected'
    
    # What the button actually does
    def execute(self, context):
        regprefix = bpy.data.scenes['Blender Data'].analysis_props.region_prefix
        
        # Get the selected regions objects, which will be the wireframe version since the solid regions are unselectable
        selregs = selectedregions()
        for ob in selregs:
            if '_RegionWire' in ob.name:
                # Show the corresponding solid region
                solidregionname = ob.name.split('Wire')[0]+'Solid'
                bpy.data.objects[solidregionname].hide = False 
                bpy.data.objects[solidregionname].hide_render = False               
                # Make the wireframe object visible as standard (non X-ray mode, effectively hidden from view with solid 
                # object visible)
                ob.show_x_ray = False
                
                # Special case of WholeCube, always hidden from renders so we can see the main axes
                if 'WholeCube' in ob.name:
                    ob.hide_render = True
               
        return {"FINISHED"}
    

# Hybrid button where the wireframe object is shown with X-ray but the solid object is also visible
class HybridRegionButton(bpy.types.Operator):
    bl_idname = 'hybridregion.button'             # Name of operator
    bl_label = 'Solid region button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Display selected regions as a combination of wireframes (visible even if behind data) and opaque objects. Not possible in 2D viewing mode - reverts to wire.'
    
    # What the button actually does
    def execute(self, context):
        regprefix = bpy.data.scenes['Blender Data'].analysis_props.region_prefix
        
        # Get the selected region objects, which will be the wireframe version since the solid regions are unselectable
        selregs = selectedregions()
        for ob in selregs:
            if '_RegionWire' in ob.name:
                # Show the corresponding solid region
                solidregionname = ob.name.split('Wire')[0]+'Solid'
                bpy.data.objects[solidregionname].hide = False
                bpy.data.objects[solidregionname].hide_render = False 
                # Make the wireframe object visible in X-ray mode
                ob.show_x_ray = True
                
                # Special case of WholeCube, always hidden from renders so we can see the main axes
                if 'WholeCube' in ob.name:
                    ob.hide_render = True                
                                
        return {"FINISHED"}
    

# Generate region map button
class GenerateRegionMapButton(bpy.types.Operator):
    bl_idname = 'genregionmap.button'              # Name of operator
    bl_label = 'Generate region map button'        # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Generate the selected map or contour plot. Note that it may be hidden by other visible maps - see the toggle buttons below. Much faster in 2D mode, especially renzograms !'

    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['GenerateRegionMapButton.py'].as_string())        
        return {"FINISHED"}
        

# Select region map button. Selects the specified map for the currently selected region(s)
class SelectRegionMapButton(bpy.types.Operator):
    bl_idname = 'selectregionmap.button'          # Name of operator
    bl_label = 'Select region map button'         # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Select the contours or maps for the selected region(s) without selecting the region itself'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['SelectRegionMapButton.py'].as_string())                               
        return {"FINISHED"}
    
    
# Delete region map button. Same selection procedure but then deletes the maps
class DeleteRegionMapButton(bpy.types.Operator):
    bl_idname = 'deleteregionmap.button'          # Name of operator
    bl_label = 'Delete region map button'         # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Delete the contours or maps for the selected region(s) without deleting the region itself. NOTE : the region itself must be selected, not necessarily the map'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['DeleteRegionMapButton.py'].as_string())           
        return {"FINISHED"}    


# Query NED button
class QueryNEDButton(bpy.types.Operator):
    bl_idname = 'queryned.button'              # Name of operator
    bl_label = 'Query NED button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Query NED using the (optional) selected parameters. If regions are selected, an HTML page (NEDQuery.html) will be opened from which each can be examined. If no regions are selected, the query is run at the cursor position'
    
    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        AP = bpy.data.scenes['Blender Data'].analysis_props
        
        # Disable print world coordinates
        AP.wcsprint = False
        
        # Run the query script
        exec(bpy.data.texts['QueryNEDButton.py'].as_string()) 
        
        # Restore printing world coordinates
        AP.wcsprint = True 
                        
        return {"FINISHED"}            
        
                   
# Query SDSS button
class QuerySDSSButton(bpy.types.Operator):
    bl_idname = 'querysdss.button'              # Name of operator
    bl_label = 'Query SDSS button'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Query SDSS. If regions are selected, an HTML page (SDSSQuery.html) will be opened from which each can be examined. If no regions are selected, the query is run at the cursor position'
    
    # What the button actually does
    def execute(self, context):
        # Simplify syntax
        AP = bpy.data.scenes['Blender Data'].analysis_props
        
        # Disable print world coordinates
        AP.wcsprint = False
        
        # Run the query script        
        exec(bpy.data.texts['QuerySDSSButton.py'].as_string()) 
        
        # Restore printing world coordinates
        AP.wcsprint = True 
                        
        return {"FINISHED"}
    
    
# Generate masks for miriad button
class MaskFitsButton(bpy.types.Operator):
    bl_idname = 'maskfits.button'       # Name of operator
    bl_label = 'Mask FITS'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Generate the miriad command to mask the selected regions of the FITS file. Saved as MiriadMask.txt'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['MaskFITSButton.py'].as_string())                
        return {"FINISHED"}
    
    
# Extract subset FITS button
class MakeFitsButton(bpy.types.Operator):
    bl_idname = 'makefits.button'       # Name of operator
    bl_label = 'Make FITS'              # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Generate the miriad command to extract the selected regions of the FITS file into multiple small FITS files. Useful for viewing individual features. Saved as ExtractRegions.txt'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['MakeFITSButton.py'].as_string())         
        return {"FINISHED"}


# Miriad quick inspect button. Runs interactively, but also produces an output file
# Task documentation : https://www.atnf.csiro.au/computing/software/miriad/doc/mbspect.html
class MiriadQuickButton(bpy.types.Operator):
    bl_idname = 'miriadquick.button'               # Name of operator
    bl_label = 'Miriad quick'                      # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Quick inspection of a single source. Saves an input parameter file, but all measurement output is only written to the terminal. Use this to check settings, then do "Mirad full" to save everything'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['MiriadQuickButton.py'].as_string())        
        return {"FINISHED"}
    
    
# Miriad full output button
class MiriadFullButton(bpy.types.Operator):
    bl_idname = 'fulloutput.button'               # Name of operator
    bl_label = 'Miriad full'                      # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Run miriad and save the whole output (input and measured parameters) to a file. Recommened to only use this on one source at a time. Spectrum saved as ***_logspec.txt'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['MiriadFullButton.py'].as_string())         
        return {"FINISHED"}
    
    
# Redraw axes button - redraws the axes for the whole cube
class RecalculateAxesButton(bpy.types.Operator):
    bl_idname = 'recalcaxes.button'               # Name of operator
    bl_label = 'Miriad full'                      # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Re-plot the main FITS file axes using the specified spectral axis coordinate system. To re-plot region axes, using the \'Region Mapping\' panel below'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['RecalculateAxesButton.py'].as_string())          
        return {"FINISHED"}
    
    
# Sum flux in nice neat cuboids button
class SumFluxCubesButton(bpy.types.Operator):
    bl_idname = 'sumfluxcubes.button'         # Name of operator
    bl_label = 'Cuboids'                      # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Calculate the total flux in the selected regions. Very fast, but regions must be perfect, non-rotated cuboids or result will be wrong. Output printed to the terminal'
    
    # What the button actually does
    def execute(self, context):   
        # Simplify syntax
        AP = bpy.data.scenes['Blender Data'].analysis_props
        
        reglist = selectedregions()
        
        print('')
        print('Calculating flux in selected regions, assuming regular, non-rotated cuboids :')
        
        for thisob in reglist:
            # Set a Blender parameter to hold the object, so the main script can access it
            AP.regobaxes = thisob.name
            print('Summing flux inside',thisob.name+'...')
                    
            # Call the simple summation script
            exec(bpy.data.texts['MakeMap_SumFlux.py'].as_string())
        
        print('')    
        print('Done !')

        return {"FINISHED"}


# Sum flux in arbitrary coordinates button
class SumFluxMonkeyButton(bpy.types.Operator):
    bl_idname = 'sumfluxmonkey.button'               # Name of operator
    bl_label = 'Arbitrary'                           # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Calculate the total flux in the selected regions of arbitrary shape. Slow, and somewhat experimental - use carefully ! Output is printed to the terminal'
    
    # REFERENCE : Abandoned methods in SumFlux2, SumFlux4, CalculateSumFlux
    # SumFlux5 takes an existing point cloud and does the flux summation and conversion to text files. This is now called
    # within SumFluxArbitrary (the working script) to simplify the operations, but is still called independently for the
    # recalculate button (in case the user makes manual adjustments to the point cloud)
    
    # What the button actually does
    def execute(self, context):   
        # Simplify syntax
        AP = bpy.data.scenes['Blender Data'].analysis_props
                
        print('')
        print('Calculating flux in selected region/object using exact solver method.')
        print('This works well for arbitrary meshes, but can be slow.')
        print('Also saves the point cloud coordinates and point flux data in a text file "_PointCloud.txt"')
          
        # Execute the script that solves the general conditions. Generates a point cloud and sums the values at each
        # position
        exec(bpy.data.texts['MakeMap_SumFluxArbitrary.py'].as_string())
        
        print('')    
        print('Done !')

        return {"FINISHED"}


# Redo the calculation of the flux sum for the selected point cloud, enabling user to make manual adjustments if needed
class SumFluxRecalculateButton(bpy.types.Operator):
    bl_idname = 'sumfluxrecalculate.button'          # Name of operator
    bl_label = 'Arbitrary'                           # Not used for buttons
    bl_options = {"REGISTER", "UNDO"}
    bl_description ='Recalculate the flux sum for the selected point cloud, so the user can make manual changes if needed'
    
    # What the button actually does
    def execute(self, context):
        exec(bpy.data.texts['MakeMap_SumFlux5.py'].as_string())        
        return {"FINISHED"}

        

# PART THREE - CUSTOM PROPERTIES

# Define the properties for our custom buttons and parameters. Will be assigned the prefix analysis_props, see the register 
# subroutine below (this avoids conflict with custom_props defined in the display menu)
class AnalysisPropertyGroup(bpy.types.PropertyGroup):
    # Files
    analysis_fits_file = bpy.props.StringProperty(name='', default='*.fits; *.FITS, *.fit; *.FIT', description='Specify FITS file to work with (may be different from data displayed)')
    miriad_file = bpy.props.StringProperty(name='', default='*.mir; *.MIR', description='Specify Miriad file to work with (may be different from data displayed)', update=miriadfile_func)    
    
    # Full file paths, not shown in GUI
    analysis_fullfilename = bpy.props.StringProperty(name='', description='Full path to analysis file')
    miriad_fullfilename = bpy.props.StringProperty(name='', description='Full path to Miriad file')
    
    # Input name for coordinate query
    commonname = bpy.props.StringProperty(name='', description='Get sky coordinates by querying for common names. Does not yet retrieve redshift information')
 
    # Axes label scaling (for whole cube)
    axscale = bpy.props.FloatProperty(name='', soft_min = 0.0, soft_max=100.0, step=0.1, default=1.0, description='Set the size of the axis labels for the main cube. For axes around regions, see the TxSz parameter in the Region Mapping panel', update=axisrescale_func)

    # Whether or not the axscale update function is enabled or not
    dorescale = bpy.props.BoolProperty(name='', description='', default=True)
        
    # World coordinates
    coordsys = bpy.props.EnumProperty(items=[('equatorial', 'Equatorial', 'Use equatorial J2000 coordinates. RA will be in units of time for sexigesimal and units of arc for the decimal entry box'),('galactic', 'Galactic', 'Use galactic coordinates')], default='equatorial', name='Coordinate system', description='Choose the coordinate system for the entry boxes (does not affect the axes). Note that changing the system updates the coordinates to the current cursor position', update=coordchange_func)
   
    rahh = bpy.props.IntProperty(name='', min=0, max=359, step=1, default=0, description='Right Ascension hours', update=sextodec_func)
    ramm = bpy.props.IntProperty(name='', min=0, max=59, step=1, default=0, description='Right Ascension minutes', update=sextodec_func)
    rass = bpy.props.FloatProperty(name='', min=0, max=59.9, step=0.1, default=0.0, description='Right Ascension seconds', update=sextodec_func)
    
    ralon = bpy.props.FloatProperty(name='', min=0.0, max=360.0, step=0.1, default=0.0, precision=8, description='Decimal Right Ascension (J2000) or galactic longitude, in degrees of arc', update=dectosex_func)
    
    # Declination hours needs to be a float so the user can enter negative values. Contatins an update function so it will
    # always be rounded to an integer value.
    dchh = bpy.props.FloatProperty(name='', min=-90, max=90, step=100.0, default=0, precision=0, description='Declination hours. To use negative declinations please enter exactly "-0.0"', update=sextodec_func)
    dcmm = bpy.props.IntProperty(name='', min=0, max=59, step=1, default=0, description='Declination minutes', update=sextodec_func)
    dcss = bpy.props.FloatProperty(name='', min=0, max=59.9, step=0.1, default=0.0, description='Declination seconds', update=sextodec_func)

    dclat = bpy.props.FloatProperty(name='', min=-90.0, max=90.0, step=0.1, default=0.0, precision=8, description='Decimal Declination (J2000) or galactic latitude, in degrees of arc', update=dectosex_func)
    
    # Properties determining whether we should update the various coordinate boxes or not, to prevent recursion
    updatsexc = bpy.props.BoolProperty(name='', default=True)
    updatelon = bpy.props.BoolProperty(name='', default=True)
    updatelat = bpy.props.BoolProperty(name='', default=True)

    # Velocity (spectral axis in world coordinate units)
    wcvel = bpy.props.FloatProperty(name='', soft_min=-1000.0, max=20000.0, step=1.0, description='Spectral axis in specified units (usually km/s)')
    
    # Pixel coordinates. Soft limits restrict the mouse scaling but the user can enter higher values with the keyboard
    xx = bpy.props.IntProperty(name='', soft_min=0, soft_max=2000, step=1, description='X pixel position', update=xpixpos_func)
    yy = bpy.props.IntProperty(name='', soft_min=0, soft_max=2000, step=1, description='Y pixel position', update=ypixpos_func)
    zz = bpy.props.IntProperty(name='', soft_min=0, soft_max=2000, step=1, description='Z pixel position', update=zpixpos_func)

    # Toggle orthographic or perspective view
    ortho_view = bpy.props.BoolProperty(name='Ortho', description='Toggle orthographic or perspective viewing mode', default=True, update=orthopersp_func)
    
    # Region properties
    region_prefix = bpy.props.StringProperty(name='', description='Region prefix. Naming convention is Prefix_NNN')
    region_count =  bpy.props.IntProperty(name='', soft_min=0, soft_max=999, step=1, default=0, description='Region counter. Use 0 to select all regions of the specified prefix')

    # Region shape menu
    # Syntax is ID, label, description.
    # ID is the script-internal name of the property, the thing we actually access.
    # Label is what's shown directly in the GUI.
    # Description is what's shown in the tooltip.
    region_shape = bpy.props.EnumProperty(items = [('cuboid', 'Cuboid', 'Simple rectangles... in 3D !'), ('sphere', 'Sphere', 'Also known as round things'), ('cone', 'Cone', 'In case you find something shaped like an ice cream'), ('cylinder', 'Cylinder', 'Another kind of round thing'), ('monkey', 'Suzanne', 'Everyone\'s favourite monkey'), ('wholecube', 'Whole Cube', 'Create a cuboid region of the same dimensions and at the same position as the whole data cube')], default='cuboid', name='Region shape', description='Shape of new regions. IMPORTANT : most task will only work correctly for cuboids !', update=check_wholecube_func)

    # Region colour picker
    region_colour = bpy.props.FloatVectorProperty(name='',subtype='COLOR',default=(0.0,0.0,0.0),soft_min=0.0,soft_max=1.0,description='Click to open a colour picker to choose the colour of the selected regions, just to make them look nicer', update=setregcolour_func)

    
    # Mapping/contour parameters
    cmin = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, step=0.1, description='Minimum displayed level or contour value', default=0.001 ,update=checkmaplimits)
    cstp = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, step=0.1, description='Contour step interval', default=0.1, update=checkmaplimits)
    cmax = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=100.0, step=0.1, description='Maximum displayed level or contour value', default=1.0, update=checkmaplimits)
    # Hard contour thickness values to ensure it can never be negative
    cthk = bpy.props.FloatProperty(name='', min=0.0, max=10.0, step=0.1, default=0.1, description='Contour thickness (also minimum isosurface opacity). Use 0 for wireframe objects - good for rendered figures, but do not show up well in the interactive 3D view. Can be used to update existing contours, if selected', update=setthick_func)
    map_colours = bpy.props.EnumProperty(items = [('gray', 'Grey', 'Simple greyscale'), ('hot', 'Hot', 'Fiery colours'),('cold', 'Cold', 'Blue fire'),('fire','Fire','Even more fiery'),('red','Red','Simply red'),('yellow','Yellow','Basic yellow'),('green','Green','Always more so on the other side'),('cyan','Cyan','Blue but with a more pretentious name'),('purple','Purple','Like Mace Windu\'s lightsabre'),('highcont','High contrast','Greyscale for very low dynamic range'),('jet','Basic rainbow','A nice rainbow'),('RdBu','Red-white-blue','Red, white and blue'),('cool','Blue-purple','Cyan through magenta'),('RdYlBu','Red-yellow-blue','Exactly what it sounds like'),('RdYlGn','Red-yellow-green','Exactly what it sounds like'),('Spectral','Spectral','Pale, subtle rainbow'),('viridis','Viridis','Dark purple through green and yellow'),('plasma','Plasma','Purple through yellow'),('hsv','Cyclic rainbow','Lowest and highest values have the same colour'),('brg','Blue-red-green','Dark blue through red and bright green'),('gist_rainbow','Bright rainbow','More quantised, brighter rainbow'),('rainbow','Pale rainbow','Smooth, pale rainbow'),('nipy_spectral','Quantised rainbow','Dark, quantised rainbow'),('prism','Rapid cyclic rainbow','Multiple repeating rainbows'),('Accent','Quantised colours','Series of discrete colours'),('PuOr','Orange-purple','Orange through white and then purple'),('autumn','Autumn','Pure red through yellow'), ('solid', 'Solid', 'Solid : use a single colour from the colour picker to the right. For contours only - not used for renzograms, maps, or isosurfaces')], default='gist_rainbow', name='Contour / map colours', description='Colour scheme for the maps or contours (except SDSS)', update=mapcolours_check)

    # Toggle button for whether contours should use multiplicative values, and/or maps should use a logarithmic CTF
    log_maps = bpy.props.BoolProperty(name='x / Logs', description='Use a logarithmic colour transfer function for the maps, and/or use the contour step as a multiplier (must be greater than 1.0 !) for contours. NOT SUPPORTED FOR VELOCITY MAPS', update=checkmaplimits)

    # Toggle button to select whether mapping parameters should use the absolute values or normalised. 
    # This is set up in the same way as a drop-down menu, but the "expand=True" keyword is used when placing the GUI button
    # itself.
    mappingmode = bpy.props.EnumProperty(items=[('actual', 'Actual', 'Actual - maps and contours will use the values specified'),('norm', 'Normalised', 'Normalised - the maps and contours will use the values as percentages of the maximum within the region')], default='actual', name='Map scaling mode', description='Choose whether the mapping values refer to actual or normalised data values')
    
    # Toggle maps to be opaque or transparent
    mapopacity = bpy.props.EnumProperty(items=[('opaque', 'Opaque', 'New and currently selected maps will be opaque. More easily visible, but only one can be shown at any time'),('transparent', 'Transparent', 'New and currently selected maps will be partially transparent. Harder to see, but easier to view multiple maps at once')], default='opaque', name='Map transparency', description='Enable transparent or opaque maps', update=togglemaptransparency_func)

    # Select which type of map to select or generate
    map_type = bpy.props.EnumProperty(items = [('flux', 'Integrated flux map', 'Moment 0 (integrated flux)'), ('pflux', 'Peak flux map', 'Moment 1 (peak flux)'), ('velocity', 'Velocity map', 'Moment 1 (velocity) map'), ('disp', 'Velocity dispersion', 'Moment 2 (velocity dispersion) map'), ('fluxcont', 'Integrated flux contours', 'Moment 0 (integrated flux) contours. Remember, integration changes the numerical values so it\'s a good idea to use "normalise" to find a good estimate of the values'), ('pfluxc', 'Peak flux contours', 'Peak flux contours'), ('renzo', 'Renzogram', 'Renzogram : plot a single contour (uses the lowest level) for each channel, coloured according to the spectral channel'), ('iso', 'Isosurfaces', '3D surfaces of equal flux levels. For best view, disable FITS file view and use "Plain Surfaces" in the shading tab in the Advanced Options of the Display panel. Use "clip alpha" to hide and reveal surfaces'), ('iso_seg', 'Pregenerated segmentation map', 'Display objects in a pre-generated segmentation map (e.g. from SoFiA or other object-finder) as isosurfaces. Object number and minimum contour level should be 1 or greater'), ('sdss', 'SDSS RGB', 'Show the SDSS RGB image inside the selected region(s)'), ('axes', 'Axes', 'Plot axes for the selected region(s). Useful for making static figures. NOTE : may give ugly and innacurate results for regions smaller than one pixel !')], default='fluxcont', name='Map type', description='Plot different kinds of maps or contours within the selected regions', update=mapcolours_check)

    # Select which spectral range to use when computing renzograms or contour plots
    map_colourspace = bpy.props.EnumProperty(items = [('global', 'Global', 'Use the full spectral range of the cube'), ('local', 'Local', 'Use the spectral range of each individual region separately'), ('selected', 'Selected', 'Use the spectral range for the whole group of selected objects')], default='global', name='Map/contour colour scaling range', description='When plotting contours, colour is based on the spectral position within the cube. This can be based on the selected objects maximum or individual spectral range, or the global coordinate')
    
    # Contour colour picker
    contour_colour = bpy.props.FloatVectorProperty(name='Colour',subtype='COLOR',default=(1.0,1.0,1.0),soft_min=0.0,soft_max=1.0,description='If using the \'solid\' colour scheme, click to open a colour picker to choose the base colour of the contour material. Not used for renzograms, and ignored if any colour scheme other than \'solid\' is selected')

    # Font scale for axes and renzogram
    fscale = bpy.props.FloatProperty(name='TxSz', soft_min=0.0001, soft_max=100.0, step=0.1, description='Scale of the text used for the axes and renzogram labels', default=1.0 ,update=fontscale_func)
    
    # Toggles for which region-derived objects to show. When called, use "toggle='True' to show them as toggle buttons rather
    # than tickboxes
    # These properites are handled in the 3DAutoView script, not this one
    show_axes = bpy.props.BoolProperty(name='Axes', description='Show the region axes')
    show_fmaps = bpy.props.BoolProperty(name='Flux', description='Show the integrated or peak flux map')
    show_fconts = bpy.props.BoolProperty(name='F. conts', description='Show the integrated or peak flux contours')
    show_renzo = bpy.props.BoolProperty(name='Renzo', description='Show the renzogram')
    show_vmap = bpy.props.BoolProperty(name='V. map', description='Show the velocity map')
    show_vdmap = bpy.props.BoolProperty(name='Vdisp.', description='Show the velocity disperson map')
    show_sdss = bpy.props.BoolProperty(name='SDSS', description='Show the SDSS image')
    show_iso = bpy.props.BoolProperty(name='Iso', description='Show the isosurfaces')
    show_labels = bpy.props.BoolProperty(name='Annotations', description='Show the annotations')
    show_cameras = bpy.props.BoolProperty(name='Cameras', description='Show the camera rigs')
    show_points = bpy.props.BoolProperty(name='Point clouds', description='Show the point clouds')
    
    # Query options for NED
    ned_mode = bpy.props.EnumProperty(items=[('classic', 'Classic', 'Classic - use the classic NED interface; simpler but with fewer options'),('modern', 'Modern', 'Modern - Use the modern NED interface; more complex but with more options')], default='modern', name='NED mode', description='Choose which type of NED interface to display for NED queries')
    ned_galaxies = bpy.props.BoolProperty(name='Galaxies', description='When querying NED with the classic interface, only return galaxies (or parts of galaxies or similar). Otherwise returns all objects.')
    ned_redshifts = bpy.props.BoolProperty(name='Redshifts', description='When querying NED with the classic interface, only return objects with measured redshifts')
    ned_fov = bpy.props.FloatProperty(name='FOV', min=0, max=100, default=0.0, description='Fied of view for queries (arcminutes for NED, arcseconds for SDSS). Set 0 to use the size of the box(es), if any selected')


    # Msbpect parameters
    xrmin = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=20000.0, step=1.0, description='Minimum x-axis value (typically velocity in km/s) for computing the spectrum')
    xrmax = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=20000.0, step=1.0, description='Maximum x-axis value (typically velocity in km/s) for computing the spectrum')
    yrmin = bpy.props.FloatProperty(name='', soft_min=-1.0, soft_max=1.0, step=1.0, description='Minimum y-axis value (typically flux) displayed in the spectrum, not used in any calculations')
    yrmax = bpy.props.FloatProperty(name='', soft_min=-1.0, soft_max=1.0, step=1.0, description='Minimum y-axis value (typically flux) displayed in the spectrum, not used in any calculations')

    xauto = bpy.props.BoolProperty(name='Auto', default=True, description='Override the set values and automatically set a sensible x-range (+/- 2,000 km/s from the centre of the source, if possible)')
    yauto = bpy.props.BoolProperty(name='Auto', default=True, description='Override the set values and automatically set a sensible y-range for the display. Generally works well unless a much stronger source is also present in the spectrum')

    mauto = bpy.props.BoolProperty(name='Auto', default=True, description='Override the set values and automatically mask parts of the spectrum based on any overlapping regions along the spectrum. Unlike the manual option, this can mask multiple sections, but may be less accurate. See help file for more info')
    mwmin = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=20000.0, step=1.0, description='Mask (lower bound) part of the spectrum from the baseline and rms calculations')
    mwmax = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=20000.0, step=1.0, description='Mask (upper bound) part of the spectrum from the baseline and rms calculations')
    
    pauto = bpy.props.BoolProperty(name='Auto', default=True, description='Set the profile spectral range using the currently active region')
    pwmin = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=20000.0, step=1.0, description='Spectral profile window (lower bound) over which the source is measured')
    pwmax = bpy.props.FloatProperty(name='', soft_min=0.0, soft_max=20000.0, step=1.0, description='Spectral profile window (upper bound) over which the source is measured')

    xmenu = bpy.props.EnumProperty(items = [('default', 'Default', 'Use the native value of the file'), ('chann', 'Channel', 'Channel numbers'), ('velo', 'VELO', 'Radio velocity convention. Miriad may label the spectrum "RELATIVISTIC" but this is a miriad bug'), ('felo', 'FELO', 'Optical velocity convention'), ('freq', 'FREQ', 'Frequency. If selected, use the same for the FRELLED display in the "Spectral Coordinates" panel, but this is not well tested')], default='default', name='Spectral plotting axis', description='Spectral axis units for plotting')
    ymenu = bpy.props.EnumProperty(items = [('point', 'Point', 'Compute the total flux by weighting the values according to the beam parameters. Suitable for point sources but inaccurate for extended emission'), ('sum', 'Sum', 'Compute the flux by a simple sum of the values within the region. Suitable for extended emission, inaccurate for point sources'), ('average', 'Average', 'Average of the summed flux within the pixels')], default='point', name='Flux integration', description='Choose how to compute the total flux measured within the profile window')

    hann = bpy.props.IntProperty(name='Hanning', soft_min=1, max=13, step=2, default=0, description='Hanning smooth the spectrum. 0 = off (no smoothing). Rounded down to nearest odd value')
    ordr = bpy.props.IntProperty(name='Poly n', min=-10, max=10, step=1, default=-1, description='Fit an nth order polynomial to the spectral baseline before measurements. If negative, the plot will show the data after subtraction; if positive, the fitted polynomial will be shown as an extra line')
    wdth = bpy.props.IntProperty(name='Width', min=0, max=15, step=1, description='Position fitting fits a Gaussian in a box of this width to each channel, rounded down to nearest odd number (set to 0 to use the size of the region). Also important for computing the flux if the y-axis is \'sum\' or \'average\'')
    psft = bpy.props.BoolProperty(name='Use posfit', description='Find a more accurate estimate of the source position by finding the centroid of a Gaussian in each channel. If only one region is selected, the cursor position will be updated to the new position. Note that miriad itself will usually fail if the fitted position is too far away, but on occasion it can apparently fit a position many degrees away from the source without raising an error message !')

    dvce = bpy.props.EnumProperty(items = [('xserve', 'XSERVE', 'Plot the spectrum to the screen without saving to a file. Not used if multiple regions selected'), ('ps', 'Postscript', 'Plot the spectrum to a postscript file, named according to the region(s)'), ('none', 'None', 'None - show no graphical output, only ASCII')], default='xserve', name='Graphical plotting device', description='Plot the spectrum directly to a screen or to a file. Interactive XSERVE will be disabled if multiple regions selected')
    cmmt = bpy.props.StringProperty(name='', default='Comments ?', description='Add an optional comment to the spectrum. Single or double quotation marks cannot be used and will be ignored')

    # Not shown in the GUI - used to set whether to run miriad interactively or not
    miriad_interact = bpy.props.BoolProperty(name='', description='', default=True)
    
    # Note shown in the GUI - manually specify the projection
    ForceProjection = bpy.props.StringProperty(name='', default='', description='')

    # Toggle display of FITS file
    show_fits = bpy.props.BoolProperty(name='Show FITS file', default=True, description='Toggle display of FITS file. Hiding data makes it inspect individual region maps. May need to jiggle the mouse a bit to refresh the display when re-enabling the view', update=showfits_func)

    # Spectral axis parameters
    restfreq_menu = bpy.props.EnumProperty(items = [('hi', 'HI', '21 cm (neutral atomic hydrogen) emission line at 1.4 GHz'), ('co10', 'CO(1-0)', 'Carbon monoxide (1-2) line'), ('co21', 'CO(2-1)', 'Carbon monxide (2-1) line'), ('splat', 'Splatalogue', 'Open the online Splatalogue tool to find the rest frequency of every line any sane person could ever possibly want to know')], default='hi', name='Preset spectral lines', description='Choose rest frequency from some common lines', update=restfq_update)
    restfreq_string = bpy.props.StringProperty(name='', default='1420.40575 MHz', description='Manually enter the rest frequency and units. Use the format VALUE UNITS, where UNITS can be MHz or GHz. This is only used if the reset frequency is not found in the FITS header')
    spectral_menu = bpy.props.EnumProperty(items = [('default', 'DEFAULT', 'Use the native spectral axis units of the data cube (actually a cheat for now, just sets it to optical !)'), ('felo', 'FELO', 'Optical velocity convention (km/s)'), ('velo', 'VELO', 'Radio velocity convention (km/s)'), ('freq', 'FREQ', 'Frequency (in MHz or GHz depending on the units chosen in the rest frequency box'), ('relat', 'Relativistic', 'True line of sight velocity accounting for effects of special relativity'), ('pix', 'Pixels', 'Ignores any WCS present (including for the spatial axes) and uses pixel coordinates instead')], default='default', name='Spectral axis convention', description='Choose the units to use when plotting the spectral axis')
    hide_main_axes = bpy.props.BoolProperty(name='Hide', description='Toggle display of main FITS file axes (region axes are controlled from the \'Region Mapping\' panel below). Only works once data has been loaded. Also hides regions, but not maps', update=hidemainaxes_func)


    # Choose to use BlenderMask or WCSMask file for region import. Only shown in a pop-up menu, when needed - NOT ACTUALLY
    # USED, SEE POPUPEXAMPLE
    importfile = bpy.props.EnumProperty(items=[('blend', 'Blender', 'BlenderMask.txt - regions will have correct size, but the current FITS file displayed must have identical world and pixel coordinates'),('wcs', 'WCS', 'WCSMask.txt - imported regions will be at the correct location even if the current WCS does not match the original file, but their size will not be correct')], default='blend', name='Import file', description='Choose which file to use for importing regions')

    # Name of a region object to use when generating axes
    regobaxes = bpy.props.StringProperty(name='', description='Object for plotting region axes')
    
    # Filename of image maps to load (generated from regions)
    mapimagefilename = bpy.props.StringProperty(name='', description='')
    
    
    # Import method to use when importing regions from a file (not shown in GUI)
    importregionmethod = bpy.props.IntProperty(name='', description='')
    # File name for importing regions
    maskfilename = bpy.props.StringProperty(name='', description='')
    
    
    # Parameter to enable or disable printing the world coordinates when using the Where Am I routine (not shown in the GUI)
    wcsprint = bpy.props.BoolProperty(name='', description='', default=True)
    
    
    # Parameter to store what the current frame should be, using the projection viewing buttons. Simply setting the current
    # frame does not cause the scene to update reliably, so this forces it (checked in ThreeDViewAuto). Set as a string so it
    # can have the value None when no update is needed
    thisframe = bpy.props.StringProperty(name='', default='None', description='')
    
    
    # EXPERIMENTAL
    TestArrayProperty = bpy.props.FloatVectorProperty(name='', description='', default=(0.0, 0.0, 0.0), subtype='MATRIX')

    
    
# PART FOUR - DRAW THE GUI

# File shelf
# Set up which files to analyse - the FITS file and also the miriad file. This lets the user visualise one file and analyse 
# another
# Default parameters will be set from the main GUI script. The user can override them from this menu without affecting the 
# display file
class FileAccessToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel10"         # Not sure if needed
    bl_label = "Files"                  # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Analysis"       # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        # To use multiple columns we need to split the layout
        split = layout.split()
        # Split the row in twain
        col1 = split.row(align=False)
        # Add an extra label to the shelf
        col1.label('Select FITS file to analyse')
        col1.operator("helpanalysisfiles.button", icon='QUESTION', text='')
        
        # Second column holds the FITS toggle
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_fits', toggle=True)
        
        # Split again to put the FITS file boxes on another row
        split = layout.split()
        row = split.row(align=True)
        # Add the box showing the custom string, i.e. the filename
        row.prop(bpy.data.scenes['Blender Data'].analysis_props, 'analysis_fits_file')
        # Add the file loading button. First parameter refers to bl_idname in the the above Classes
        row.operator("analysisfile.button", icon='FILE_FOLDER', text='')


# Spectral coordinates panel
class CoordinateSetupToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel11"         # Not sure if needed
    bl_label = "Spectral coordinates"   # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Analysis"       # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        row = layout.row(align=False)
        row.label(text='Setup spectral coordinate system')
        row.operator("helpspectral.button", icon='QUESTION', text='')
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'restfreq_menu', text='')
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'restfreq_string')
        
        split = layout.split()
        col2= split.row(align=False)
        col2.prop(bpy.data.scenes['Blender Data'].analysis_props, 'spectral_menu', text='')
        col2.prop(bpy.data.scenes['Blender Data'].analysis_props, 'hide_main_axes', toggle=True)
        
        split = layout.split()
        col3 = split.row(align=False)
        col3.label('Label size :')
        col3.prop(bpy.data.scenes['Blender Data'].analysis_props, 'axscale')
                
        col3= split.row(align=False)
        col3.operator('recalcaxes.button', text = 'Redraw')
         

# Navigation buttons
class NavigationToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel12"         # Not sure if needed
    bl_label = "Navigation"             # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Analysis"       # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        row = layout.row(align=False)
        row.label(text='Set and display cursor coordinates')
        row.operator("helpnav.button", icon='QUESTION', text='')        
        
        split = layout.split()
        
        col1 = split.row(align=True)
        scale_col1 = col1.row()
        scale_col1.scale_x = 0.5
        scale_col1.operator('resolvename.button', text = 'Get sky coords')
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'commonname')
        
        split = layout.split()
        col2 = split.row(align=False)
        col2.label('Coordinate system :')
        col2 = split.row(align=True)
        col2.prop(bpy.data.scenes['Blender Data'].analysis_props, 'coordsys', expand=True)
        
        split = layout.split()
        col2 = split.row(align=False)        
        col2.label('Sexigesimal RA[J2000]   / Galactic')
        
        col3 = split.row(align=True)
        col3.prop(bpy.data.scenes['Blender Data'].analysis_props, 'rahh')
        col3.prop(bpy.data.scenes['Blender Data'].analysis_props, 'ramm')
        col3.prop(bpy.data.scenes['Blender Data'].analysis_props, 'rass')

        split = layout.split()
        col4 = split.row(align=False)
        col4.label('Sexigesimal Dec[J2000] / Galactic')
        
        col5 = split.row(align=True)
        col5.prop(bpy.data.scenes['Blender Data'].analysis_props, 'dchh')
        col5.prop(bpy.data.scenes['Blender Data'].analysis_props, 'dcmm')
        col5.prop(bpy.data.scenes['Blender Data'].analysis_props, 'dcss')
        
        split = layout.split()
        col6 = split.row(align=False)
        col6.label('Decimal RA[J2000] / longtiude')
        col6 = split.row(align=False)
        col6.prop(bpy.data.scenes['Blender Data'].analysis_props, 'ralon')
        
        split = layout.split()
        col6 = split.row(align=False)
        col6.label('Decimal Dec[J2000] / latitude')
        col6 = split.row(align=False)
        col6.prop(bpy.data.scenes['Blender Data'].analysis_props, 'dclat')
        
        split = layout.split()
        col6 = split.row(align=False)
        col6.label('Velocity (km/s)')
        col6.prop(bpy.data.scenes['Blender Data'].analysis_props, 'wcvel')
        
        split = layout.split()
        col7 = split.row(align=False)
        col7.label('Pixel coordinates')
        
        col8 = split.row(align=True)
        col8.prop(bpy.data.scenes['Blender Data'].analysis_props, 'xx')
        col8.prop(bpy.data.scenes['Blender Data'].analysis_props, 'yy')
        col8.prop(bpy.data.scenes['Blender Data'].analysis_props, 'zz')
        
        # Apply/find current position
        split = layout.split()
        col9 = split.row(align=False)
        col9.operator('whereami.button', text = 'Where am I ?')
        col9.operator('takemethere.button', text = 'Take me there !')
        
        split = layout.split()
        col10 = split.row(align=False)
        col10.operator('centrecursor.button', text = 'Centre cursor')
        col10.operator('peakcursor.button', text = 'Peak cursor')
        
        split = layout.split()
        col11 = split.row(align=False)
        col11.label('Views :')
        col11.prop(bpy.data.scenes['Blender Data'].analysis_props, 'ortho_view', toggle=True)
        
        col12 = split.row(align=False)
        col12.operator('viewxy.button', text='XY')
        col12.operator('viewxz.button', text='XZ')
        col12.operator('viewzy.button', text='ZY')
        

# Region shelf
# Set up regions : add, delete, rename, select, display as wirefame or solid
class RegionSetupToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel13"         # Not sure if needed
    bl_label = "Region setup"           # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Analysis"       # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout

        row = layout.row(align=False)
        row.label(text='Set up regions for the analysis tasks')
        row.operator("helpmakereg.button", icon='QUESTION', text='')

        # Basics of scaling...
        # Counter-intuitively, we need to make the name button BIGGER than normal. The reason is that the count button will 
        # then rescale itself to fit the remaining (smaller) space)=
        #row = layout.row(align=True)
        #scale_row = row.row()
        #scale_row.scale_x = 1.5
        #scale_row.prop(bpy.data.scenes['Blender Data'].analysis_props, 'region_prefix')
        
        #row.prop(bpy.data.scenes['Blender Data'].analysis_props, 'region_count')
        
        # Special setup since we need to scale the prefix and counter buttons. We create two "columns", one of which we 
        # recale. But they're not columns in the usual sense, but really parts of the row.
        # First column
        split = layout.split()
        col1 = split.row(align=True)
        scale_col1 = col1.row()
        scale_col1.scale_x = 1.75
        scale_col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'region_prefix')
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'region_count')
        
        # Second column
        col2 = split.row(align=False)
        col2.prop(bpy.data.scenes['Blender Data'].analysis_props, 'region_shape', text='')
        col2.operator('renameregion.button', text = 'Rename')
        
        # Start a new row for the next set of buttons, which are all regular size
        split = layout.split()
        col3 = split.row(align=False)
        col3.operator('addregion.button', text='Add')
        col3.operator('deleteregion.button', text='Delete')
        col3.operator('importregion.button', text='Import')
        col3.operator('exportregion.button', text='Export')
        
        split = layout.split()
        col4 = split.row(align=False)
        col4.operator('selectregion.button', text='(Un)select')
        col4.prop(bpy.data.scenes['Blender Data'].analysis_props, 'region_colour')
        col5 = split.row(align=True)
        col5.operator('wireregion.button', text='Wire')
        col5.operator('solidregion.button', text='Solid')
        col5.operator('hybridregion.button', text='Hybrid')


# Region mapping. Used to generate the maps and contours which appear inside regions
class RegionMappingToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel14"         # Not sure if needed
    bl_label = "Region mapping"         # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Analysis"       # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        row = layout.row(align=False)
        row.label(text='Generate maps and contours within selected regions')
        row.operator("helpregmap.button", icon='QUESTION', text='')

        split = layout.split()
        col1 = split.row(align=True)
        col1.label(text='Set contour/map levels to display')
               
        split = layout.split()
        col1 = split.row(align=True)
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'cmin')
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'cstp')
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'cmax')
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'cthk')
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'log_maps', toggle=True)
        #col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'map_colours')
        
        split = layout.split()
        col2 = split.row(align=True)
        col2.label(text='Map data scaling')
        col3 = split.row(align=True)
        col3.label(text='Map display')
        
        split = layout.split()
        col4 = split.row(align=True)
        col4.prop(bpy.data.scenes['Blender Data'].analysis_props, 'mappingmode', expand=True)
        col5 = split.row(align=True)
        col5.prop(bpy.data.scenes['Blender Data'].analysis_props, 'mapopacity', expand=True)
        
        split = layout.split()
        col6 = split.row(align=True)
        col6.label('Map type and colours')
        
        split = layout.split()
        col7 = split.row(align=False)
        col7.prop(bpy.data.scenes['Blender Data'].analysis_props, 'map_type', text='')
        col7.prop(bpy.data.scenes['Blender Data'].analysis_props, 'map_colours', text='')
        col7.prop(bpy.data.scenes['Blender Data'].analysis_props, 'map_colourspace', text='')
        col7.prop(bpy.data.scenes['Blender Data'].analysis_props, 'contour_colour', text='')

        split = layout.split()
        col7 = split.row(align=False)
        col7.operator('genregionmap.button', text='Generate')
        col7.operator('selectregionmap.button', text='Select')
        col7.operator('deleteregionmap.button', text='Delete')
        col7.prop(bpy.data.scenes['Blender Data'].analysis_props, 'fscale')
        
        split = layout.split()
        col8 = split.row(align=True)
        col8.label('Toggle map display of selected regions')
        split = layout.split()
        col9 = split.row(align=True)
        col9.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_axes', toggle=True)
        col9.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_fmaps', toggle=True)
        col9.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_fconts', toggle=True)
        col9.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_renzo', toggle=True)
        
        split = layout.split()
        col10 = split.row(align=True)
        col10.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_vmap', toggle=True)
        col10.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_vdmap', toggle=True)
        col10.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_sdss', toggle=True)
        col10.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_iso', toggle=True)
        
        split = layout.split()
        col11 = split.row(align=True)
        col11.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_labels', toggle=True)
        col11.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_cameras', toggle=True)
        col11.prop(bpy.data.scenes['Blender Data'].analysis_props, 'show_points', toggle=True)      

        # Sum flux options
        split = layout.split()
        col12 = split.row(align=False)
        col12.label('Sum flux :')
        col12.operator('sumfluxcubes.button', text='Cubes')
        col12.operator('sumfluxmonkey.button', text='Arbitrary')
        col12.operator('sumfluxrecalculate.button', text='Recalculate')
        

# Query NED and the SDSS
class QueryToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel15"         # Not sure if needed
    bl_label = "Query external databses"# Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Analysis"       # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        
        row = layout.row(align=False)
        row.label(text='Query NED and the SDSS')
        row.operator("helpquery.button", icon='QUESTION', text='')

        split = layout.split()
        col1 = split.row(align=False)
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'ned_mode', expand=True)
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'ned_galaxies')
        col1.prop(bpy.data.scenes['Blender Data'].analysis_props, 'ned_redshifts')
               
        split = layout.split()
        col2 = split.row(align=False)
        col2.label('Query FOV :')
        col2.prop(bpy.data.scenes['Blender Data'].analysis_props, 'ned_fov')
        col2.operator('queryned.button', text='NED')
        col2.operator('querysdss.button', text='SDSS')



# Miriad operations
class MiriadToolShelf(bpy.types.Panel):    
    bl_idname = "panel.panel16"         # Not sure if needed
    bl_label = "Miriad operarions"      # Labels the panel
    bl_space_type = "VIEW_3D"           # Main area
    bl_region_type = "TOOLS"            # Sub-area. Use "TOOL_PROPS" to appear in a seperate section rather than a tab in the tools pane
    bl_category = "FITS Analysis"       # Label of the tool tab. If already exists, panel will be merged into that tab

    # Draw the buttons themselves
    def draw(self, context):
        # Parameter that controls the button positions etc.
        layout = self.layout
        row = layout.row(align=False)
        row.label(text='Select Miriad file to analyse')
        row.operator("helpmir.button", icon='QUESTION', text='')   

        # Add the miriad file browser
        row = layout.row(align=True)
        row.prop(bpy.data.scenes['Blender Data'].analysis_props, 'miriad_file')
        # Add the file loading button. First parameter refers to bl_idname in the the above Classes
        row.operator("miriadfile.button", icon='FILE_FOLDER', text='')

        layout.label('Basic miriad tasks')
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.operator('maskfits.button')
        col1.operator('makefits.button')
        
        split = layout.split()
        col1 = split.row(align=False)
        col1.label('Mbspect spectral analysis')
        split = layout.split()
        col2 = split.row(align=False)
        col2.label('X axis :')
        col2.prop(bpy.data.scenes['Blender Data'].analysis_props, 'xmenu', text='')
        col3 = split.row(align=True)
        col3.label('Y axis :')
        col3.prop(bpy.data.scenes['Blender Data'].analysis_props, 'ymenu', text='')
        
        split = layout.split()
        col4 = split.row(align=False)
        col4.label('X range :')
        col4.prop(bpy.data.scenes['Blender Data'].analysis_props, 'xauto', toggle=True)
        col5 = split.row(align=True)
        col5.prop(bpy.data.scenes['Blender Data'].analysis_props, 'xrmin')
        col5.prop(bpy.data.scenes['Blender Data'].analysis_props, 'xrmax')
        
        split = layout.split()
        col6 = split.row(align=False)
        col6.label('Y range :')
        col6.prop(bpy.data.scenes['Blender Data'].analysis_props, 'yauto', toggle=True)
        col7 = split.row(align=True)
        col7.prop(bpy.data.scenes['Blender Data'].analysis_props, 'yrmin')
        col7.prop(bpy.data.scenes['Blender Data'].analysis_props, 'yrmax')
        
        split = layout.split()
        col8 = split.row(align=False)
        col8.label('Mask :')
        col8.prop(bpy.data.scenes['Blender Data'].analysis_props, 'mauto', toggle=True)
        col9 = split.row(align=True)
        col9.prop(bpy.data.scenes['Blender Data'].analysis_props, 'mwmin')
        col9.prop(bpy.data.scenes['Blender Data'].analysis_props, 'mwmax')
        
        split = layout.split()
        col10 = split.row(align=False)
        col10.label('Profile :')
        col10.prop(bpy.data.scenes['Blender Data'].analysis_props, 'pauto', toggle=True)
        col11 = split.row(align=True)
        col11.prop(bpy.data.scenes['Blender Data'].analysis_props, 'pwmin')
        col11.prop(bpy.data.scenes['Blender Data'].analysis_props, 'pwmax')
        
        split = layout.split()
        col12 = split.row(align=False)
        col12.prop(bpy.data.scenes['Blender Data'].analysis_props, 'hann')
        col12.prop(bpy.data.scenes['Blender Data'].analysis_props, 'ordr')
        
        split = layout.split()
        col13 = split.row(align=False)
        col13.prop(bpy.data.scenes['Blender Data'].analysis_props, 'wdth')
        col13.prop(bpy.data.scenes['Blender Data'].analysis_props, 'psft', toggle=True)
        
        split = layout.split()
        col14 = split.row(align=False)
        col14.prop(bpy.data.scenes['Blender Data'].analysis_props, 'dvce', text='')
        col14.prop(bpy.data.scenes['Blender Data'].analysis_props, 'cmmt')
        
        split = layout.split()
        col15 = split.row(align=False)
        col15.label('Operations :')
        col16 = split.row(align=False)
        col16.operator('miriadquick.button')
        col16.operator('fulloutput.button')
        
        

# PART FIVE - REGISTRATION    
        
# Register the panels and properties so they can be used        
def register():
    bpy.utils.register_class(AnalysisPropertyGroup)
    # Enable the custom property group class in the scene context
    bpy.types.Scene.analysis_props = bpy.props.PointerProperty(type=AnalysisPropertyGroup)
    bpy.utils.register_class(HelpLoadingButton)
    bpy.utils.register_class(HelpSpectralButton)
    bpy.utils.register_class(HelpNavigateButton)
    bpy.utils.register_class(HelpMakeRegionsButton)
    bpy.utils.register_class(HelpRegionMapButton)
    bpy.utils.register_class(HelpQueryButton)
    bpy.utils.register_class(HelpMiriadButton)
    bpy.utils.register_class(AnalysisFileBrowserButton)
    bpy.utils.register_class(MiriadFileBrowserButton)
    bpy.utils.register_class(FileAccessToolShelf)
    bpy.utils.register_class(ResolveNameButton)
    bpy.utils.register_class(CoordinateSetupToolShelf)
    bpy.utils.register_class(NavigationToolShelf)
    bpy.utils.register_class(RegionSetupToolShelf)
    bpy.utils.register_class(RegionMappingToolShelf)
    bpy.utils.register_class(QueryToolShelf)
    bpy.utils.register_class(MiriadToolShelf)
    bpy.utils.register_class(WhereAmIButton)
    bpy.utils.register_class(TakeMeThereButton)
    bpy.utils.register_class(CentreCursorButton)
    bpy.utils.register_class(PeakCursorButton)
    bpy.utils.register_class(ViewXYButton)
    bpy.utils.register_class(ViewXZButton)
    bpy.utils.register_class(ViewZYButton)
    bpy.utils.register_class(RenameRegionButton)
    bpy.utils.register_class(AddRegionButton)
    bpy.utils.register_class(DeleteRegionButton)
    bpy.utils.register_class(ImportRegionButton)
    bpy.utils.register_class(ExportRegionButton)
    bpy.utils.register_class(SelectRegionButton)
    bpy.utils.register_class(UnselectRegionButton)
    bpy.utils.register_class(WireRegionButton)
    bpy.utils.register_class(SolidRegionButton)
    bpy.utils.register_class(HybridRegionButton)
    bpy.utils.register_class(GenerateRegionMapButton)
    bpy.utils.register_class(SelectRegionMapButton)
    bpy.utils.register_class(DeleteRegionMapButton)
    bpy.utils.register_class(QueryNEDButton)
    bpy.utils.register_class(QuerySDSSButton)
    bpy.utils.register_class(MaskFitsButton)
    bpy.utils.register_class(MakeFitsButton)
    bpy.utils.register_class(MiriadQuickButton)
    bpy.utils.register_class(MiriadFullButton)
    bpy.utils.register_class(RecalculateAxesButton)
    bpy.utils.register_class(SumFluxCubesButton)
    bpy.utils.register_class(SumFluxMonkeyButton)
    bpy.utils.register_class(SumFluxRecalculateButton)
    
    
# If we want to disable the script we need to unregister stuff
def unregister():
    # Delete the custom property pointer
    del bpy.types.Scene.analysis_props 
    # Now we can continue to unregister classes normally
    bpy.utils.unregister_class(HelpLoadingButton)
    bpy.utils.unregister_class(HelpSpectralButton)
    bpy.utils.unregister_class(HelpNavigateButton)
    bpy.utils.unregister_class(HelpMakeRegionsButton)
    bpy.utils.unregister_class(HelpRegionMapButton)
    bpy.utils.unregister_class(HelpQueryButton)
    bpy.utils.unregister_class(HelpMiriadButton)    
    bpy.utils.unregister_class(AnalysisPropertyGroup)
    bpy.utils.unregister_class(AnalysisFileBrowserButton)
    bpy.utils.unregister_class(MiriadFileBrowserButton)
    bpy.utils.unregister_class(FileAccessToolShelf)
    bpy.utils.unregister_class(ResolveNameButton)
    bpy.utils.unregister_class(CoordinateSetupToolShelf)
    bpy.utils.unregister_class(NavigationToolShelf)
    bpy.utils.unregister_class(RegionSetupToolShelf)
    bpy.utils.unregister_class(RegionMappingToolShelf)
    bpy.utils.unregister_class(QueryToolShelf)
    bpy.utils.unregister_class(MiriadToolShelf)
    bpy.utils.unregister_class(WhereAmIButton)
    bpy.utils.unregister_class(TakeMeThereButton)
    bpy.utils.unregister_class(CentreCursorButton)
    bpy.utils.unregister_class(PeakCursorButton)
    bpy.utils.unregister_class(ViewXYButton)
    bpy.utils.unregister_class(ViewXZButton)
    bpy.utils.unregister_class(ViewZYButton)
    bpy.utils.unregister_class(RenameRegionButton)
    bpy.utils.unregister_class(AddRegionButton)
    bpy.utils.unregister_class(DeleteRegionButton)
    bpy.utils.unregister_class(ImportRegionButton)
    bpy.utils.unregister_class(ExportRegionButton)
    bpy.utils.unregister_class(SelectRegionButton)
    bpy.utils.unregister_class(DeleteRegionMapButton)
    bpy.utils.unregister_class(UnselectRegionButton)
    bpy.utils.unregister_class(WireRegionButton)
    bpy.utils.unregister_class(SolidRegionButton)
    bpy.utils.unregister_class(HybridRegionButton)
    bpy.utils.unregister_class(GenerateRegionMapButton)
    bpy.utils.unregister_class(SelectRegionMapButton)
    bpy.utils.unregister_class(QueryNEDButton)
    bpy.utils.unregister_class(QuerySDSSButton)
    bpy.utils.unregister_class(MaskFitsButton)
    bpy.utils.unregister_class(MakeFitsButton)
    bpy.utils.unregister_class(MiriadQuickButton)
    bpy.utils.unregister_class(MiriadFullButton)
    bpy.utils.unregister_class(RecalculateAxesButton)
    bpy.utils.unregister_class(SumFluxCubesButton)
    bpy.utils.unregister_class(SumFluxMonkeyButton)
    bpy.utils.unregister_class(SumFluxRecalculateButton)
    


# PART SIX - EXECUTION AND ESSENTIAL NOTES
    
register()

# For a different way to call the code, see the FRELLEDGUI.py script

# If data has already been loaded, ensure the viewing script is running
# Test if data has been loaded by looking for the "outline" object
dmode = bpy.data.scenes['Blender Data'].custom_props.viewmode
OutlineName = dmode+'WholeCubeAxes_Outline'
OutlineOb = bpy.data.objects.get(OutlineName)
if OutlineOb is not None:
    exec(bpy.data.texts['ModalViews.py'].as_string())
    
    