# Script to save the display file
# Numerical values are rounded to 5 significant figures. This is better than rounding to some fixed number of decimal points
# since the dynamical range can be unlimited, and since the values are stored as strings anyway, reading them back in won't
# cause any problems
# Another advantage of using significant figures rather than absolute precision is that there's no need to have different
# checks for small and large numbers

# Script executed by : FRELLEDGUI.py

import bpy

print('Saving display file...')

# Simplify syntax
FP = bpy.data.scenes['Blender Data'].figures_props
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# File we want to save depends on how this operation was called. If from this the main GUI, then use the user's location :
if FP.displayfiletype == 'None':
    dispfile = open(CP.display_filepath,'w')
    
# But if called from the buttons in the figures panel, ignore the user's choice and save it with the appropriate name in the 
# correct subdirectory
if FP.displayfiletype == 'Start' or FP.displayfiletype == 'End' or FP.displayfiletype == 'Middle':
    # Check the subdirectory exists, and if not, create it
    if os.path.isdir('AnimationDisplayFiles') == False:
        os.mkdir('AnimationDisplayFiles')          
    subdir = '/AnimationDisplayFiles/'
    
    # Set the file name
    if FP.displayfiletype == 'Start':
        displayfilename = blenddir+subdir+'DisplayFile_'+str(FP.start_frame).zfill(3)+'.txt'
    if FP.displayfiletype == 'End':
        displayfilename = blenddir+subdir+'DisplayFile_'+str(FP.end_frame).zfill(3)+'.txt'
    if FP.displayfiletype == 'Middle':
        displayfilename = blenddir+subdir+'DisplayFile_'+str(bpy.context.scene.frame_current).zfill(3)+'.txt'
        
    # Now we can save the file
    dispfile = open(displayfilename,'w')


# We need to load the full FITS filename (with path) for the actual variable...
dispfile.write('Full FITS file = '+str(CP.fullfilename)+'\n')
# ... but only show the file (without path) in the GUI - this is used when naming textures and suchlike
dispfile.write('FITS file name = '+str(CP.fits_file)+'\n')
dispfile.write('Hide main axes = '+str(AP.hide_main_axes)+'\n')
dispfile.write('Viewing mode = '+str(CP.viewmode)+'\n')
dispfile.write('Logarithmic TTF = '+str(CP.use_logs)+'\n')
dispfile.write('Colour scheme = '+str(CP.ColourScheme)+'\n')
dispfile.write('Minimum data value = '+format(CP.dmin,'.5g')+'\n')      
dispfile.write('Maximum data value = '+format(CP.dmax,'.5g')+'\n')
# Alpha and  clip alpha will always be large   
dispfile.write('Alpha = '+format(CP.alpha,'.5g')+'\n')
dispfile.write('Clip alpha = '+format(CP.clip_alpha,'.5g')+'\n')
bc = CP.base_colour
dispfile.write('Base R colour = '+format(bc[0],'.5g')+'\n')
dispfile.write('Base G colour = '+format(bc[1],'.5g')+'\n')
dispfile.write('Base B colour = '+format(bc[2],'.5g')+'\n')
dispfile.write('Export XY = '+str(CP.e_xy)+'\n')
dispfile.write('Export XZ = '+str(CP.e_xz)+'\n')
dispfile.write('Export ZY = '+str(CP.e_zy)+'\n')
dispfile.write('Import XY = '+str(CP.i_xy)+'\n')
dispfile.write('Import XZ = '+str(CP.i_xz)+'\n')
dispfile.write('Import ZY = '+str(CP.i_zy)+'\n')
dispfile.write('Use different colour/transparency = '+str(CP.diff_colourrange)+'\n')
dispfile.write('Log CTF = '+str(CP.log_colours)+'\n')
dispfile.write('Minimum data colour value = '+format(CP.dcmin,'.5g')+'\n')
dispfile.write('Maximum data colour value = '+format(CP.dcmax,'.5g')+'\n')        
dispfile.write('Main alpha mode = '+str(CP.mainalphamode)+'\n') 
dispfile.write('Main colour mode = '+str(CP.maincolourmode)+'\n') 
dispfile.write('Second alpha mode = '+str(CP.secondalphamode)+'\n')
dispfile.write('Second colour mode = '+str(CP.secondcolourmode)+'\n') 
dispfile.write('Stretch cube = '+str(CP.do_stretch)+'\n')
dispfile.write('Sparse sampling = '+str(CP.sparse_sample)+'\n')
dispfile.write('Use velocity map = '+str(CP.velocity_map)+'\n')
dispfile.write('Velocity colour scheme = '+str(CP.VColourScheme)+'\n')
dispfile.write('Use multi-component display = '+str(CP.multi_component)+'\n')
dispfile.write('Second FITS file name = '+str(CP.second_fits_file)+'\n')
dispfile.write('Second FITS file = '+str(CP.secondfullfilename)+'\n')
dispfile.write('Multi-component display mode = '+str(CP.multivol_mode)+'\n')
dispfile.write('Logarithmic TF for second transparency component = '+str(CP.use_mvlogs)+'\n')
dispfile.write('Second FITS colour scheme = '+str(CP.MColourScheme)+'\n')
dispfile.write('Second FITS minimum data value = '+format(CP.mdmin,'.5g')+'\n')
dispfile.write('Second FITS maximum data value = '+format(CP.mdmax,'.5g')+'\n')        
dispfile.write('Second FITS different colour/transparency = '+str(CP.diff_mcolourrange)+'\n')
dispfile.write('Second FITS log CTF = '+str(CP.log_mcolours)+'\n')
dispfile.write('Second FITS minimum data colour value = '+format(CP.dcmmin,'.5g')+'\n')
dispfile.write('Second FITS maximum data value = '+format(CP.dcmmax,'.5g')+'\n')
dispfile.write('Contour minimum value = '+format(AP.cmin,'.5g')+'\n')
dispfile.write('Contour step value = '+format(AP.cstp,'.5g')+'\n')
dispfile.write('Contour maximum value = '+format(AP.cmax,'.5g')+'\n')
dispfile.write('Contour thickness value = '+format(AP.cthk,'.5g')+'\n')

# Current frame. Only used for animations but useful to have
actualscenename = CP.viewmode
# If called from the main GUI script, just get the actual current frame
if FP.displayfiletype == 'None' or FP.displayfiletype == 'Middle':
    currentframe = bpy.data.scenes[actualscenename].frame_current
# If called from the Figures GUI, get the start or end frame value instead
if FP.displayfiletype == 'Start':
   currentframe = FP.start_frame
if FP.displayfiletype == 'End':
    currentframe = FP.end_frame
            
dispfile.write('Current frame = '+str(currentframe)+'\n')    

# Render file path and base name. Use the user's specification unaltered if doing a single shot :
if FP.displayfiletype == 'None':
    print('Writing generic display path')  
    dispfile.write('Render file path = '+FP.render_fullfilename +'\n')
# Otherwise, add the frame number as a suffix :
if FP.displayfiletype != 'None':
    renderfilename = os.path.basename(FP.render_fullfilename)
    renderdirectry = os.path.dirname(FP.render_fullfilename)
    
    # If the user didn't explicitly set the file path using the browser, the file path can be corrupt. In this case set a 
    # sensible default
    if renderfilename == '' or renderdirectry == '':
        print('Render file path error ! Use the file browser in the "Camera animation control" panel.')
        print('Reverting to default directory ../Movie/Render_00X.png...')
        if os.path.isdir('Movie') == False:
            os.mkdir('Movie')          
        renderdirectry = os.path.join(blenddir, 'Movie')
        renderfilename = 'Render.png'

    correctedname = renderfilename.split('.png')[0]+'_'+str(currentframe).zfill(3)+'.png'
    bpy.context.scene.render.filepath = os.path.join(renderdirectry, correctedname)
    dispfile.write('Render file path = '+str(bpy.context.scene.render.filepath)+'\n')
    
dispfile.write('Use camera rotation = '+str(FP.enable_camrotate)+'\n')

dispfile.write('Analysis FITS file name = '+str(AP.analysis_fits_file)+'\n')
dispfile.write('Analysis FITS file path = '+str(AP.analysis_fullfilename)+'\n')           
       
dispfile.close()

# Reset the file type so the user can save it where they need it to be
FP.displayfiletype = 'None'