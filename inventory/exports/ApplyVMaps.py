# Script to set the parameters and generate the velocity maps ('Update velocity maps' / apply.vmaps button in GUI script)

# Script executed by : FRELLEDGUI.py

import bpy

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
        
# Write all the neccessary settings to a file that the image rendering script will use
# Special version different from that for the main Load Data button. Ignores the button status and sets the parameters such 
# that the image rendering script will ONLY produce the velocity maps
operationsfile = open('OperationsFile.txt','w')
operationsfile.write('filename = '+str(CP.fits_file)+'\n')
operationsfile.write('viewmode = '+str(CP.viewmode)+'\n')
operationsfile.write('uselogs = '+str(CP.use_logs)+'\n')
operationsfile.write('main_colour_scheme = '+str(CP.ColourScheme)+'\n')
operationsfile.write('displaymin = '+str(format(CP.dmin,'.5g')+'\n'))
operationsfile.write('displaymax = '+str(format(CP.dmax,'.5g')+'\n'))
operationsfile.write('export_xy = False'+'\n')
operationsfile.write('export_xz = False'+'\n')
operationsfile.write('export_zy = False'+'\n')
operationsfile.write('DifferentColours = '+str(CP.diff_colourrange)+'\n')
operationsfile.write('LogColours = '+str(CP.log_colours)+'\n')
operationsfile.write('ColourDisplaymin = '+str(format(CP.dcmin,'.5g')+'\n'))
operationsfile.write('ColourDisplaymax = '+str(format(CP.dcmax,'.5g')+'\n'))
operationsfile.write('sparse_sample = '+str(CP.sparse_sample)+'\n')
operationsfile.write('velocitymap = True'+'\n')
operationsfile.write('velocity_col = '+str(CP.VColourScheme)+'\n')
operationsfile.write('multi_component = '+str(CP.multi_component)+'\n')
operationsfile.write('filename2 = '+str(CP.secondfullfilename)+'\n')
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

# Produce the images
print('Rendering velocity maps...')
#thispy = str(sys.prefix)+'\\bin\\python.exe'
subprocess.check_call([thispy, './FRELLEDScripts/External_RenderImages.py'])

# Run the Load Images script, but in a special way so as to only load the velocity maps
print('Applying the velocity maps...')
CP.use_main_textures = False
if CP.viewmode == '3D':
    exec(bpy.data.texts['LoadImages.py'].as_string())
if CP.viewmode == '2D':
    exec(bpy.data.texts['LoadImages2D.py'].as_string())
    
# Reset the textures parameter so it doesn't interfere with future operations
CP.use_main_textures = True

# Call the texture mode update script to refresh the display (needed when removing velocity maps)
exec(bpy.data.texts['SetTextureModes.py'].as_string())