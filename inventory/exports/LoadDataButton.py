# Operation of the main Load Data button

# PSEUDOCODE
# - Prelimaries, check files defined if needed
# - Write FITS header file
# - Create the axes using the default settings : try to do real axes unless pixels chosen, revert to pixels if failure occurs
# - Write a settings text file that the image rendering script can read
# - Run the external image rendering script
# - Count the number of blank images available in each projection
# - If any are inadequate, recreate the whole lot in sufficient numbers
# - Load the images into the appropriate texture slots
# - Move or change the visibility of the blanks (this is probably done already in the LoadImages script)
# - Alter the material settings
# - Enable the modal views operator.
# - Centre cursor
# - Recenter view on cursor

# Script executed by : FRELLEDGUI.py

import imp

# Script imported as function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# Disable printing the world coordinates to the terminal
AP.wcsprint = False

# Set sparse sampling to 0 in 2D mode
if CP.viewmode != '3D':
    CP.sparse_sample = 0

# Generic check statement that everything's okay. Error messages will be set elsewhere, sometimes in the other scripts
okaytoproceed = True
# Presume the WCS is suitable (many checks throughout that this is indeed the case)
CP.good_wcs = True


# Check if filenames have been set
if CP.fullfilename == '' or CP.fullfilename == '*.fits, .FITS, .fit, .FIT':
    okaytoproceed = False
    popup('No valid FITS file selected', "File not set")
    CP.good_wcs = False     # So that the script won't try and call WhereAmI later
    
# Check secondary FITS file is specified, if needed
if CP.multi_component == True:
    if CP.second_fits_file == '*.fits, .FITS, .fit, .FIT' or CP.secondfullfilename == '':
        okaytoproceed = False
        popup('No FITS file specified !', 'No file !')
        print('Please select a secondary FITS file to load, or nothing will happen.')
        CP.good_wcs = False     # So that the script won't try and call WhereAmI later

# If the the files are not the obvious default values, check the files actually exist
if okaytoproceed == True:
    if os.path.isfile(CP.fullfilename) == False:
        okaytoproceed = False
        popup('File not found !', 'No file !')
        print('FITS file not found. The main file either does not exist or is not a file (e.g. a directory).')
        CP.good_wcs = False

    # Same for the secondary file, if needed
    if CP.multi_component == True:
        if os.path.isfile(CP.secondfullfilename) == False:
            okaytoproceed = False
            popup('Secondary file not found !', 'No file !')
            print('Secondary FITS file not found. Either it does not exist or is not a file (e.g. a directory).')
            CP.good_wcs = False
    

# Run the basic setup script. Although this has already been run on starting the menu, it may not necessarily have affected 
# the settings in the current screen (i.e. it will apply to Scripting but not to FRELLED).
if okaytoproceed == True:
    # DISABLED. This causes problems when adding new objects via the spacebar menu, and it doesn't appear to be necessary
    # anyway
    #exec(bpy.data.texts['DisplaySetup.py'].as_string())

    # Temporarily disable the modal views script, if it was already running
    CP.use_modal_views = False

    # Enable using the second file, if in multi-component Volume mode
    if CP.multi_component == True and CP.multivol_mode == 'Volume':
        CP.do_second = True
        
    # Disable the second file, if not in multi-component mode or in Colour mode (external script uses the multicomponent
    # parameter itself as well)
    if CP.multi_component == False or CP.multivol_mode == 'Colour':
        CP.do_second = False
    

# Subroutine to write all the neccessary settings to a file that the image rendering script will use
# The different data ranges for different components are always written, regardless of whether they've been enable or not. 
# This is checked in the external rendering script
# format(number,'.5g') rounds to 5 significant places, rather than decimal places. Returns a string
def writeimagesettings():
    operationsfile = open('OperationsFile.txt','w')
    operationsfile.write('filename = '+str(CP.fits_file)+'\n')
    operationsfile.write('viewmode = '+str(CP.viewmode)+'\n')
    operationsfile.write('uselogs = '+str(CP.use_logs)+'\n')
    operationsfile.write('main_colour_scheme = '+str(CP.ColourScheme)+'\n')
    operationsfile.write('displaymin = '+str(format(CP.dmin,'.5g')+'\n'))
    operationsfile.write('displaymax = '+str(format(CP.dmax,'.5g')+'\n'))
    operationsfile.write('export_xy = '+str(CP.e_xy)+'\n')
    operationsfile.write('export_xz = '+str(CP.e_xz)+'\n')
    operationsfile.write('export_zy = '+str(CP.e_zy)+'\n')
    operationsfile.write('DifferentColours = '+str(CP.diff_colourrange)+'\n')
    operationsfile.write('LogColours = '+str(CP.log_colours)+'\n')
    operationsfile.write('ColourDisplaymin = '+str(format(CP.dcmin,'.5g')+'\n'))
    operationsfile.write('ColourDisplaymax = '+str(format(CP.dcmax,'.5g')+'\n'))
    operationsfile.write('sparse_sample = '+str(CP.sparse_sample)+'\n')
    operationsfile.write('velocitymap = '+str(CP.velocity_map)+'\n')
    operationsfile.write('velocity_col = '+str(CP.VColourScheme)+'\n')
    operationsfile.write('multi_component = '+str(CP.multi_component)+'\n')
    operationsfile.write('filename2 = '+str(CP.second_fits_file)+'\n')
    operationsfile.write('multivolume_type = '+str(CP.multivol_mode)+'\n')
    operationsfile.write('multivolume_uselogs = '+str(CP.use_mvlogs)+'\n')
    operationsfile.write('multivolume_colours = '+str(CP.MColourScheme)+'\n')
    operationsfile.write('multivolume_datamin = '+str(round(CP.mdmin,5))+'\n')
    operationsfile.write('multivolume_datamax = '+str(round(CP.mdmax,5))+'\n')
    operationsfile.write('mulitvolume_diffcols = '+str(CP.diff_mcolourrange)+'\n')
    operationsfile.write('mulitvolume_logcols = '+str(CP.log_mcolours)+'\n')
    operationsfile.write('mulitvolume_colmin = '+str(round(CP.dcmmin,5))+'\n')
    operationsfile.write('mulitvolume_colmax = '+str(round(CP.dcmmax,5))+'\n')
    operationsfile.write('domain = '+str(CP.do_main)+'\n') 
    operationsfile.write('dosecond = '+str(CP.do_second)+'\n')
    
    operationsfile.close()


if okaytoproceed == True:
    print('Loading FITS file')

# Run the write header script, if enabled (may be disabled externally for animations)
if okaytoproceed == True and CP.do_headeraxes == True:
    print('Writing FITS header to human-readable file...')           
    exec(bpy.data.texts['WriteHeader.py'].as_string())

# The WriteHeader script will produce its own error message if anything goes wrong
if CP.whoops is not '':
    print(CP.whoops)
    #okaytoproceed = False  DISABLED. It's not a fatal error if the cube lacks WCS just yet - we can try to use pixel
    # coordinates instead.
    
# If the header was produced successfully, draw the axes. These will try and use the WCS settings in the file or the 
# convention specified in the Analyse menu. The axes generation scripts also remove any existing axes
# As with writing the header, there is an additional check set by the animation script, since we don't need to draw the axes 
# each time if we're animating the same data set
if okaytoproceed == True and CP.do_headeraxes == True:
    # If the user wants to use WCS, try a series of options to make this work, only using pixel coordinates if all else fails
    if AP.spectral_menu != 'pix':
        # First check that the FITS header really contains a useable WCS. This is already done by the WriteHeader script
        if CP.good_wcs == False:
            print('Problem with the WCS !')
            okaytoproceed = False
            print('Error message = ',CP.whoops)
                
        # If no problems, then try to generate the WCS axes
        if okaytoproceed == True:
            # Ensure axes are generated for the entire cube and not individual regions
            CP.axistype = 'Cube'
            print('Attempting to generate WCS axes using native file specifications...')
            exec(bpy.data.texts['RealAxes.py'].as_string())
            # The script also checks if the data range is within the plotting limits. If it didn't work, use pixels instead 
            # of WCS
            if CP.good_wcs == False:
                print('WCS present but for some reason unsuitable for plotting !')
                okaytoproceed = False      
            
        # Otherwise create pixel-value axes instead
        if okaytoproceed == False:
            print('WCS absent or unuseable. Reverting to pixel axes...')               
            # Can only use pixel coordinates with 3-axis data, so first check that from the header
            fitsheadername = getheadername()
            fitsheader = open(fitsheadername,'r')
            for line in fitsheader:
                if 'NAXIS=' in line:    # Use "NAXIS=" rather than just "NAXIS" as multiple keywords contain this
                    naxis = int(line.split('=')[1])
                    if naxis >=4 :
                        print('Nope, this isn\'t going to work. Please use the FixAxes.py script in the ExtraScripts directory to reshape the cube.')
                                        
            fitsheader.close()

            if naxis <= 3:
                exec(bpy.data.texts['FakeAxes.py'].as_string())
                # Not really possible for the pixel axes script to fail
                okaytoproceed = True
    
    # If the user explicitly selects pixel coordinates for the axes, then we go straight to the FakeAxes script without 
    # needing to run any of the other checks
    if AP.spectral_menu == 'pix':
        exec(bpy.data.texts['FakeAxes.py'].as_string())
        
        
# Once the axes were rendered (one way or the other they WILL be rendered, using pixel values can't really fail) write a file 
# to tell the external image rendering script what to do    
if okaytoproceed == True:
    print('Writing operations settings...')
    writeimagesettings()
    # Not really any way this step can fail since it's just writing settings from the GUI, so no need to update the check

# Produce the images using the external script
if okaytoproceed == True:
    #thispy = str(sys.prefix)+'\\bin\\python.exe' (set in GUI script)
    subprocess.check_call([thispy, './FRELLEDScripts/External_RenderImages.py'])

# Check if all the blank images planes are available
if okaytoproceed == True:
    print('Checking all image planes are available...')
    # No idea why but the "exec" function doesn't work to call this script (complains that "slicesizes" isn't defined even
    # though it plainly is), so use the alternative method instead
    text = bpy.data.texts['CheckBlanks.py']
    ctx = bpy.context.copy()
    ctx['edit_text'] = text
    bpy.ops.text.run_script(ctx)
        
    # If the the check found any problems, remove all existing blanks (and their associated textures and materials) and create
    # a new set
    if CP.enough_blanks == False:
        print('ERROR : Insufficient images planes available !')
        print('Removing all existing planes...')
        exec(bpy.data.texts['RemoveBlanks.py'].as_string())
        print('Creating new image blanks...')
        exec(bpy.data.texts['CreateBlanks.py'].as_string())
        okaytoproceed = True
            
# Just to be on the safe side, hide all the blanks. This is necessary if we switch between FITS files without recreating the 
# blank set, as some blanks may remain visible which should be hidden (resulting in us seeing two FITS files at once)
# This only needs to be done for the 3D blanks in 3D mode. This allows us to show different files in 2D and 3D modes in the 
# same FRELLED file
if CP.viewmode == '3D':
    for ob in bpy.data.objects:
        if ('Image_XY_3D' in ob.name) or ('Image_XZ_3D' in ob.name) or ('Image_ZY_3D' in ob.name):
            ob.hide = True
            ob.hide_render = True
            
# If we now have a good number of blanks, we can load the images. This also sets their visibility status
if okaytoproceed == True:
    print('Loading data into FRELLED...')
    if CP.viewmode == '3D':
        exec(bpy.data.texts['LoadImages.py'].as_string())
    if CP.viewmode == '2D':
        exec(bpy.data.texts['LoadImages2D.py'].as_string())

        
# Re-enable modal views
# NOTE : In previous versions the viewing script was here actually executed, as it wasn't running by default. This has been
# changed so that the script is run on startup (via MainSetup.py), so that subsequently we only need to set the parameter that
# controls if it actually does anything or not   
if okaytoproceed == True:
    print('Enabling automatic views...')          
    CP.use_modal_views = True
    
    print('Done !')
               

# Centre view on cursor. We can use the view3d operator for this, but we have to define the context very rigorously
# First we define a parameter "viewingarea". We iterate over all the screen areas and continuously set the parameter, escaping
# as soon as we find the right one ("VIEW_3D")
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        viewingarea = area
        break               

# Next a similar procedure to define a parameter "viewingregion", looking for the "WINDOW" region of the area we just found
for region in area.regions:
    if region.type == "WINDOW":
        viewingregion = region
        break

space = viewingarea.spaces[0]

# Now we can use those parameter to set the viewing context
viewcontext = bpy.context.copy()
viewcontext['area'] = viewingarea
viewcontext['region'] = viewingregion
viewcontext['space_data'] = space

# Finally we can actually use the operator to centre the view ! This whole "context" thing is bollocks, really, isn't it ?
# Simple version - move view to cursor location but don't change the zoom level :
#bpy.ops.view3d.view_center_cursor(viewcontext)
# Alternate - alter zoom and centre. Centre = True resets cursor to origin so don't do that !
bpy.ops.view3d.view_all(viewcontext, center=False)


# In 2D mode, set the current frame to be the centre of the current projection. "Frame end" has already been set since the
# modal view script is running, so we don't need to check which view is active
if CP.viewmode == '2D':
    bpy.data.scenes['2D'].frame_current = int(bpy.data.scenes['2D'].frame_end/2.0)
    
    # Also enable the auto-hide function that hides all masks that do not intersect the image plane. This is also enabled when
    # switching views, but needs to be done here since we may switch to the 2D mode BEFORE loading data !
    # Set auto hide off by default
    CP.auto_hide = False
    # Go through all projections. Enable auto-hide if any image textures found
    projlist = ['XY', 'XZ', 'ZY']
    for proj in projlist:
        texname = 'Image_'+proj+'_2D_'+str(0).zfill(3)
        tex = bpy.data.textures[texname]
        if tex.image != None:
            CP.auto_hide = True
    

# Set the coordinates in the Navigation panel of the Analysis panel, so the user won't be confused
if CP.good_wcs == True:
    exec(bpy.data.texts['WhereAmI.py'].as_string())
    
# Re-enabled printing the world coordinates to the terminal
AP.wcsprint = True
       
# Deselect everything     
bpy.ops.object.select_all(action='DESELECT')

# No active objects
bpy.context.scene.objects.active = None

# Set the background and axes colours to the values specified in the Figures menu
bpy.context.user_preferences.themes['Default'].view_3d.wire = bpy.data.scenes['Blender Data'].figures_props.axes_colour
bpy.context.user_preferences.themes['Default'].view_3d.grid = bpy.data.scenes['Blender Data'].figures_props.grid_colour
bpy.context.user_preferences.themes['Default'].view_3d.space.gradients.high_gradient = bpy.data.scenes['Blender Data'].figures_props.back_colour
