# Script to load display settings from a saved text file

# Script executed by : FRELLEDGUI.py

import bpy

print('Loading display settings...')

# Simplify syntax
FP = bpy.data.scenes['Blender Data'].figures_props
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# Get the current value of updatecam. We'll disable this so we can load in the file without trying to update any animation
# info, then reset it at the end
FPupcam = FP.updatecam
FP.updatecam = False

# Scene update to ensure updatecam changed correctly
bpy.context.scene.update()

subdir = '/AnimationDisplayFiles/'

# As with saving the file, which file we open depends on whether the user did it from the main GUI or the Figures panel (used
# for animations)
# File we want to save depends on how this operation was called. If from this the main GUI, then use the user's location :
if FP.displayfiletype == 'None':
    displayfilename = CP.display_filepath
    
# But if called from the buttons in the figures panel, ignore the user's choice and load using the appropriate name in the
# correct subdirectory
if FP.displayfiletype == 'Start' or FP.displayfiletype == 'End':        
    # Set the file name
    if FP.displayfiletype == 'Start':
        displayfilename = blenddir+subdir+'DisplayFile_'+str(FP.start_frame).zfill(3)+'.txt'
    if FP.displayfiletype == 'End':
        displayfilename = blenddir+subdir+'DisplayFile_'+str(FP.end_frame).zfill(3)+'.txt'
        
# Now we can load the file, if it exists. Important to have this check, especially during animations, when some problem or 
# other may mean some files don't exist
if os.path.isfile(displayfilename) == True:
    dispfile = open(displayfilename,'r')
    
    # Now read in the file line by line. Strings can be set directly, but other times must be read in first and then converted 
    # (including booleans)
    CP.fullfilename = dispfile.readline().splitlines()[0].split(' = ')[1] # Full file with path
    CP.fits_file = dispfile.readline().splitlines()[0].split(' = ')[1]    # Name without path, shown in the GUI
    hideax = dispfile.readline().splitlines()[0].split(' = ')[1]
    AP.hide_main_axes = True if hideax == 'True' else False
    CP.viewmode = dispfile.readline().splitlines()[0].split(' = ')[1]
    # Need to convert string to proper boolean to set variable
    uselogs = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.use_logs = True if uselogs == 'True' else False
    CP.ColourScheme = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.dmin = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    CP.dmax = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    
    CP.alpha = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    CP.clip_alpha = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    
    # Base colour stored as three values
    base_R = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    base_G = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    base_B = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    CP.base_colour = [base_R, base_G, base_B]
    
    exy = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.e_xy = True if exy == 'True' else False
    exz = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.e_xz = True if exz == 'True' else False
    ezy = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.e_zy = True if ezy == 'True' else False
    
    ixy = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.i_xy = True if ixy == 'True' else False
    ixz = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.i_xz = True if ixz == 'True' else False
    izy = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.i_zy = True if izy == 'True' else False
    
    diffcolourrange = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.diff_colourrange = True if diffcolourrange == 'True' else False
    logcolours = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.log_colours = True if logcolours == 'True' else False
    CP.dcmin = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    CP.dcmax = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    
    CP.mainalphamode = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.maincolourmode = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.secondalphamode = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.secondcolourmode = dispfile.readline().splitlines()[0].split(' = ')[1]
    
    dostretch = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.do_stretch = True if dostretch == 'True' else False
    CP.sparse_sample = int(dispfile.readline().splitlines()[0].split(' = ')[1])
    
    velocitymap = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.velocity_map = True if velocitymap == 'True' else False
    CP.VColourScheme = dispfile.readline().splitlines()[0].split(' = ')[1]
    
    multicomponent = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.multi_component = True if multicomponent == 'True' else False
    CP.second_fits_file = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.secondfullfilename = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.multivol_mode = dispfile.readline().splitlines()[0].split(' = ')[1]
    usemvlogs = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.use_mvlogs = True if usemvlogs == 'True' else False
    CP.MColourScheme = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.mdmin = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    CP.mdmax = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    diffmcolourrange = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.diff_mcolourrange = True if diffmcolourrange == 'True' else False
    logmcolours = dispfile.readline().splitlines()[0].split(' = ')[1]
    CP.log_mcolours = True if logmcolours == 'True' else False
    CP.dcmmin = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    CP.dcmmax = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    AP.cmin = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    AP.cstp = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    AP.cmax = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    AP.cthk = float(dispfile.readline().splitlines()[0].split(' = ')[1])
    
    bpy.context.scene.frame_current = int(dispfile.readline().splitlines()[0].split(' = ')[1])
    bpy.context.scene.render.filepath = dispfile.readline().splitlines()[0].split(' = ')[1]
    
    rotcam = dispfile.readline().splitlines()[0].split(' = ')[1]
    FP.enable_camrotate = True if rotcam == 'True' else False            
          
    # We also need to set the file used for analysis !
    AP.analysis_fits_file    = dispfile.readline().splitlines()[0].split(' = ')[1]
    AP.analysis_fullfilename = dispfile.readline().splitlines()[0].split(' = ')[1]
    
    dispfile.close()


# Re-enable camera animations
FP.updatecam = FPupcam  

# Scene update to ensure updatecam changed correctly
bpy.context.scene.update()        
              
if os.path.isfile(displayfilename) == False:
    print('ERROR ! File not found !')
    print(displayfilename)