# Interpolate missing display files to allow animations

# Script executed by : FRELLEDFigures.py

import bpy

# Call the background colour function to ensure it's really the value we've specified
exec(bpy.data.texts['BackColourFunc.py'].as_string())
   
# Linear interpolation function
def interpolate(initial_value, final_value, startframe, endframe, curframe):
    startframe = float(startframe)
    endframe = float(endframe)
    n_frames = endframe - startframe
    curframe = float(curframe)
    
    if final_value != initial_value:
        value = (final_value - initial_value)/n_frames * (curframe - startframe) + initial_value
    if final_value == initial_value:
        value = initial_value
    
    return value

# Logarithmic interpolation function
def loginterpolate(initial_value, final_value, startframe, endframe, curframe):            
    startframe = float(startframe)
    endframe = float(endframe)
    n_frames = endframe - startframe
    curframe = float(curframe)

    # Apply a correction to allow negative and zero values, if needed
    boost = 0.0
    if (initial_value <= 0.0 or final_value <=0.0):
        boost = abs(min(initial_value, final_value)) + 1E-10
    # Adjust the extreme values so they're always just above zero
    initial_value = initial_value + boost
    final_value = final_value + boost            
    
    # Now we can safely compute logarithms
    initial_value = numpy.log10(initial_value)
    final_value = numpy.log10(final_value)
                          
    if final_value != initial_value:
        value = (final_value - initial_value)/n_frames * (curframe - startframe) + initial_value
    if final_value == initial_value:
        value = initial_value
    
    return 10.0**value         

# Open the AnimationControl file and write the header
animationfile = open(blenddir+'/AnimationDisplayFiles/AnimationControl.txt','w')
animationfile.write('# List here all the display files to animate, or just "ANIMATION=OFF" to disable batch animation'+'\n')
animationfile.write('# Lines starting with "#" are treated as comments and ignored'+'\n')
animationfile.write('ANIMATION=ON'+'\n')
        
# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
FP = bpy.data.scenes['Blender Data'].figures_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# Read in the values from the start display file
FP.displayfiletype = 'Start'
print('Loading start values...')
bpy.ops.load.displayfile()

# Set the initial values of all interpolatable parameters
start_dmin = CP.dmin
start_dmax = CP.dmax
start_alpha = CP.alpha
start_clipalpha = CP.clip_alpha
start_basecolour = CP.base_colour
start_baseR = start_basecolour[0]
start_baseG = start_basecolour[1]
start_baseB = start_basecolour[2]
start_cmin = CP.dcmin
start_cmax = CP.dcmax
start_snddmin = CP.mdmin
start_snddmax = CP.mdmax
start_snccmin = CP.dcmmin
start_snccmax = CP.dcmmax
start_contmin = AP.cmin
start_contstp = AP.cstp
start_contmax = AP.cmax
start_contthk = AP.cthk        

# Read in the values from the end display file
FP.displayfiletype = 'End'
print('Loading end values...')
bpy.ops.load.displayfile()

# Set the final values of all interpolatable parameters
final_dmin = CP.dmin
final_dmax = CP.dmax
final_alpha = CP.alpha
final_clipalpha = CP.clip_alpha
final_basecolour = CP.base_colour
final_baseR = start_basecolour[0]
final_baseG = start_basecolour[1]
final_baseB = start_basecolour[2]
final_cmin = CP.dcmin
final_cmax = CP.dcmax
final_snddmin = CP.mdmin
final_snddmax = CP.mdmax
final_snccmin = CP.dcmmin
final_snccmax = CP.dcmmax 
final_contmin = AP.cmin
final_contstp = AP.cstp
final_contmax = AP.cmax
final_contthk = AP.cthk        

# Now we do the interpolation. Iterate over every frame, set each interpolatable parameter, and write the display file. Use 
# logarithmic interpolation for thise parameters where this is possible and logarthmic display is enabled
print('Interpolating values...')

for frame in range(FP.start_frame, FP.end_frame+1):
    # Set the display type to use the current frame and save to the standard subdirectory. This has to be set within the for 
    # loop since the saving operation resets the display type each time
    FP.displayfiletype = 'Middle'
    
    bpy.context.scene.frame_current = frame
    
    # Throughout, don't worry about whether colours and alpha values are different, just run the interpolation on them based 
    # on whether logs were selected. The actual rendering scripts checks of the colours and alpha values should be the same 
    # and if necessary will override the values generated here
    if CP.use_logs == False:
        CP.dmin = interpolate(start_dmin, final_dmin, FP.start_frame, FP.end_frame, frame)
        CP.dmax = interpolate(start_dmax, final_dmax, FP.start_frame, FP.end_frame, frame)
    if CP.use_logs == True:
        CP.dmin = loginterpolate(start_dmin, final_dmin, FP.start_frame, FP.end_frame, frame)
        CP.dmax = loginterpolate(start_dmax, final_dmax, FP.start_frame, FP.end_frame, frame)
    
    CP.alpha= interpolate(start_alpha, final_alpha, FP.start_frame, FP.end_frame, frame)
    CP.clip_alpha = interpolate(start_clipalpha, final_clipalpha, FP.start_frame, FP.end_frame, frame)
    
    # Colours must be computed from individual RGB values and then recombined
    Rval = interpolate(start_baseR, final_baseR, FP.start_frame, FP.end_frame, frame)
    Gval = interpolate(start_baseG, final_baseG, FP.start_frame, FP.end_frame, frame)
    Bval = interpolate(start_baseB, final_baseB, FP.start_frame, FP.end_frame, frame)
    CP.base_colour = [Rval, Gval, Bval]
    
    if CP.log_colours == False:
        CP.dcmin = interpolate(start_cmin, final_cmin, FP.start_frame, FP.end_frame, frame)
        CP.dcmax = interpolate(start_cmax, final_cmax, FP.start_frame, FP.end_frame, frame)
    if CP.log_colours == True:
        CP.dcmin = loginterpolate(start_cmin, final_cmin, FP.start_frame, FP.end_frame, frame)
        CP.dcmax = loginterpolate(start_cmax, final_cmax, FP.start_frame, FP.end_frame, frame) 
        
    if CP.use_mvlogs == False:           
        CP.mdmin = interpolate(start_snddmin, final_snddmin, FP.start_frame, FP.end_frame, frame)
        CP.mdmax = interpolate(start_snddmax, final_snddmax, FP.start_frame, FP.end_frame, frame)
    if CP.use_mvlogs == True:           
        CP.mdmin = loginterpolate(start_snddmin, final_snddmin, FP.start_frame, FP.end_frame, frame)
        CP.mdmax = loginterpolate(start_snddmax, final_snddmax, FP.start_frame, FP.end_frame, frame)                
    
    if CP.log_mcolours == False:    
        CP.dcmmin = interpolate(start_snccmin, final_snccmin, FP.start_frame, FP.end_frame, frame)
        CP.dcmmax = interpolate(start_snccmax, final_snccmax, FP.start_frame, FP.end_frame, frame)
    if CP.log_mcolours == True:    
        CP.dcmmin = loginterpolate(start_snccmin, final_snccmin, FP.start_frame, FP.end_frame, frame)
        CP.dcmmax = loginterpolate(start_snccmax, final_snccmax, FP.start_frame, FP.end_frame, frame)
        
    if AP.log_maps == False:
        AP.cmin = interpolate(start_contmin, final_contmin, FP.start_frame, FP.end_frame, frame)
        AP.cstp = interpolate(start_contstp, final_contstp, FP.start_frame, FP.end_frame, frame)
        AP.cmax = interpolate(start_contmax, final_contmax, FP.start_frame, FP.end_frame, frame)
        AP.cthk = interpolate(start_contthk, final_contthk, FP.start_frame, FP.end_frame, frame)
    if AP.log_maps == True:
        AP.cmin = interpolate(start_contmin, final_contmin, FP.start_frame, FP.end_frame, frame)
        AP.cstp = interpolate(start_contstp, final_contstp, FP.start_frame, FP.end_frame, frame)
        AP.cmax = interpolate(start_contmax, final_contmax, FP.start_frame, FP.end_frame, frame)            
        AP.cthk = loginterpolate(start_contthk, final_contthk, FP.start_frame, FP.end_frame, frame)                
    
    bpy.ops.save.displayfile()
    
    # DisplayFile names for animation always use a standard syntax so the filenames are easy to set
    animationfile.write('DisplayFile_'+str(frame).zfill(3)+'.txt'+'\n')
    

animationfile.close()
    
FP.displayfiletype = 'None'

# By default, loading the display file doesn't actually change the camera animation. Here ensure that if the user has disabled
# camera animation, this will be applied. This is done here rather than in ScriptedAnimation.py to ensure it's only done once
# (setting frame_rotate calls AnimatecamFunc.py, whic checks for selected regions and raises an error if none found - doing
# this here ensure this only happens once rather than every frame of a scripted animation)
if FP.enable_camrotate == False:
    # Setting the number of frames in a rotation to 0 effectively disables frame rotation
    FP.frame_rotate = 0