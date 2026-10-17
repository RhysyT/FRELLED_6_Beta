# Enable and generate heightfields. Also creates the lights needed for their display, if not found

# Script executed by : FRELLEDGUI.py

import bpy
import imp

# Script importeds as functions
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import CheckHeightObjects
imp.reload(CheckHeightObjects)
from CheckHeightObjects import checkheightobs

import CreateHeightObjects
imp.reload(CreateHeightObjects)
from CreateHeightObjects import createheightobs

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props


# Check if the lamps needed for the 2D heightfields are present, and if not create them
def checklamps():
    viewmode = bpy.context.scene.name
    if viewmode == '2D':
        currentscene = bpy.context.scene
        SunLamp = currentscene.objects.get('Nice sunny lamp')
        # If the lamp is found, no need to do anything. If it isn't, create it.
        if SunLamp is None:
            bpy.ops.object.lamp_add(type='SUN')
            # As is standard with bpy.ops, this will make this new object selected and active and unselect everything else
            sunlamp = bpy.context.selected_objects[0]
            # Give it some unique name to minimise possibility of conflict with something the user did
            sunlamp.name = 'Nice sunny lamp'
            
            # Set object parameters
            sunlamp.location[0] = 360.0
            sunlamp.location[1] = -60.0
            sunlamp.location[2] = 135
            sunlamp.rotation_euler[0] = numpy.radians(0)
            sunlamp.rotation_euler[1] = numpy.radians(50.0)
            sunlamp.rotation_euler[2] = numpy.radians(-40.0)
            sunlamp.scale[0] = 30.0
            sunlamp.scale[1] = 30.0
            sunlamp.scale[2] = 30.0
            
            # Set lamp parameters
            sunlamp.data.energy = 1.0
            sunlamp.data.use_specular = False
            
            # Set layers
            sunlamplayers = [False]*20
            sunlamplayers[0] = True
            sunlamplayers[1] = True
            sunlamplayers[2] = True
            sunlamp.layers = sunlamplayers
            
            # Hide from view and make unselectable
            sunlamp.hide = True
            sunlamp.hide_select = True
                                         
        # Same for the hemi lamp
        HemiLamp = currentscene.objects.get('Nice hemi lamp')
        # If the lamp is found, no need to do anything. If it isn't, create it.
        if HemiLamp is None:
            bpy.ops.object.lamp_add(type='HEMI')
            # As is standard with bpy.ops, this will make this new object selected and active and unselect everything else
            hemilamp = bpy.context.selected_objects[0]
            # Give it some unique name to minimise possibility of conflict with something the user did
            hemilamp.name = 'Nice hemi lamp'
            
            # Set object parameters
            hemilamp.location[0] = -110.0
            hemilamp.location[1] = -60.0
            hemilamp.location[2] = 160.0
            hemilamp.rotation_euler[0] = numpy.radians(45.0)
            hemilamp.rotation_euler[1] = numpy.radians(-30.0)
            hemilamp.rotation_euler[2] = numpy.radians(-30.0)
            hemilamp.scale[0] = 30.0
            hemilamp.scale[1] = 30.0
            hemilamp.scale[2] = 30.0
            
            # Set lamp parameters
            hemilamp.data.energy = 0.5
            hemilamp.data.use_specular = False
            
            # Set layers
            hemilamplayers = [False]*20
            hemilamplayers[0] = True
            hemilamplayers[1] = True
            hemilamplayers[2] = True
            hemilamp.layers = hemilamplayers   
            
            # Hide from view and make unselectable
            hemilamp.hide = True
            hemilamp.hide_select = True


okaytoproceed = True


# Unfortunately we can't combine the frame changed script (AnimateHeightfields.py, called by the MainSetup script) with the 
# modal operator : if we try and use both, the Animation script will be run every time the view changes (presumbably the modal
# operator is constantly setting the frame). So we need to disable the modal operator if we want heightfields, and turn it 
# back on when we don't (and also the auto mask script AnimateMaskVisibility.py, which reactivates the modal views script)
if CP.use_heightfields == True:
    CP.use_modal_views = False
    CP.auto_hide = False
    
    # When enabling heightfields we first need to check if the lamps needed for the shaded textured mode are present, and if 
    # not create them
    checklamps()

if CP.use_heightfields == False:
    CP.use_modal_views = True 
    CP.auto_hide = True
    
    # When disabling heightfields we don't needd to check the maps but we do need to set the shading mode back to "Textured" 
    # so that the FITS data will be visible
    

# Read the axes size parameters from the header file
fitsheaderfilename = getheadername()
headerexists = os.path.isfile(fitsheaderfilename)

# Cannot proceed if no header exists
if headerexists == False :
    okaytoproceed = False
    # Also need to give a warning if trying to enable heightfields
    if CP.use_heightfields == True:
        print('Error, no FitsHeader.txt file found ! Please load the data in the conventional way before using height maps.')
        popup('Can\'t find the FitsHeader.txt file, see console', "FITS header missing !")


if okaytoproceed == True:
    fitshead = open(fitsheaderfilename,'r')
    # Get the size of the data from the header.
    for line in fitshead:
        if 'NAXIS1' in line:
            sizex = float(line.split('=')[1])
        if 'NAXIS2' in line:
            sizey = float(line.split('=')[1])    
        if 'NAXIS3' in line:
            sizez = float(line.split('=')[1])
    fitshead.close() 
 
# Only proceed in 2D mode:   
viewmode = bpy.context.scene
if viewmode == '3D':
    print('Heightfields can only be generated in 2D mode !')
    okaytoproceed = False

# Check which, if any, source planes exist and have data loaded
if okaytoproceed == True:
    sourceplanelist = checkheightsource()
    if len(sourceplanelist) == 0:
        okaytoproceed = False
        print('Error : heightfields cannot be displayed until the data has first been loaded as conventional image planes.')
        popup('Data must first be loaded as standard image planes', "No source planes found !")
        
# For each source plane that exists, check if a corresponding heightfield object also exists and has the correct
# dimensions
if okaytoproceed == True:
    for proj in sourceplanelist:
        # If there's any problem with the heighfield mesh, delete it (if it exists) and create a replacement
        if checkheightobs(proj, sizex, sizey, sizez) == False:
            createheightobs(proj, sizex, sizey, sizez)
            
        # The creation script can fail if it would exceed the vertex limit. So check again that it succeded
        if checkheightobs(proj, sizex, sizey, sizez) == False:
            okaytoproceed = False

            
# Now that we have the correct heightfield objects, we need to animate them. AnimateHeighfields.py is running as a frame
# changed script already (called by MainSetup). So to refresh the meshes we just need to change the frame.
if okaytoproceed == True:          
    # Advance the frame by 1
    bpy.data.scenes['2D'].frame_current = bpy.data.scenes['2D'].frame_current + 1
    
    # Rewind the frame by 1
    bpy.data.scenes['2D'].frame_current = bpy.data.scenes['2D'].frame_current - 1