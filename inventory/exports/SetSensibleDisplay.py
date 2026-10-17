# Sensible default parameters for the Display menu. Used for the Auto Import button

# Script executed by : FRELLEDGUI.py

CP = bpy.data.scenes['Blender Data'].custom_props

print('Setting sensible display settings...')
CP.viewmode = '3D'
CP.use_logs = False
CP.ColourScheme = 'gray'
CP.alpha = 0.1
CP.clip_alpha = 0.0
CP.base_colour
CP.e_xy = True
CP.e_xz = True
CP.e_zy = True
CP.i_xy = True
CP.i_xz = True
CP.i_zy = True
CP.diff_colourrange
CP.log_colours = False
CP.dcmin = 0.001
CP.dcmax = 100.0
CP.colourmode = 'Multiply'
CP.shadingmode = 'TEXTURED'
CP.do_stretch = True
CP.sparse_sample = True
CP.velocity_map = False
CP.VColourScheme = 'jet'
#CP.second_fits_file = '*.fits; *.FITS, *.fit; *.FIT'
CP.multi_component = False
CP.multivol_mode = 'Colour'
CP.use_mvlogs = False
CP.MColourScheme = 'hot'
CP.mdmin = 0.001
CP.mdmax = 100.0
CP.diff_mcolourrange = False
CP.log_mcolours = False
CP.dcmmin = 0.001
CP.dcmmax = 100.0 
CP.lower_cut_slider = 55
CP.upper_cut_slider = 95 