# Restore the default values of all custom properties for specified menus. Also contains the code to print out those values.

# Script executed by : FRELLEDDeveloper.py

import bpy
import os

# Get the location of the Blender file
blenddir = bpy.path.abspath("//")

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props
FP = bpy.data.scenes['Blender Data'].figures_props
DP = bpy.data.scenes['Blender Data'].develop_props

# PART ONE - PRINT OUT THE CURRENT VALUES
# This can be used to get the values in the first place. This has to be toggled by manually editting this script; it should
# really only ever be set to True in a fresh FRELLED file, otherwise there's a risk it will return values which have been 
# altered after their initial setup.
printinitial = False

if printinitial == True:
    # Go through each property group separately. First the one from the Display menu :
    print('DISPLAY MENU')
    property_names = [name for name in dir(CP) if not name.startswith("__")]
    for property_name in property_names:
        # The CP group uniquely retrieves two built-in properties, "int" and "string", which are NOT actually part of CP 
        # at all !
        if str(property_name) not in ['int', 'string']:
            property = getattr(CP, property_name)
            print(property_name+'=', property)	# Prints the name of the property and its current values
    print('\n')
    
    # Next the Analysis menu		
    print('ANALYSIS MENU')
    property_names = [name for name in dir(AP) if not name.startswith("__")]
    for property_name in property_names:
        property = getattr(AP, property_name)
        print(property_name+'=', property)	# Prints the name of the property and its current values			
    print('\n')

    # Next the Figures menu		
    print('FIGURES MENU')
    property_names = [name for name in dir(FP) if not name.startswith("__")]
    for property_name in property_names:
        property = getattr(FP, property_name)
        print(property_name+'=', property)	# Prints the name of the property and its current values		
    print('\n')

    # Finally the Developer menu		
    print('DEVELOPER MENU')
    property_names = [name for name in dir(DP) if not name.startswith("__")]
    for property_name in property_names:
        property = getattr(DP, property_name)
        print(property_name+'=', property)	# Prints the name of the property and its current values			
    print('\n')



# PART TWO - DO THE RESTORATION OF EACH PROPERTY GROUP
# Restore the Display tab
if DP.restoredisplay == True:
    CP.ColourScheme = 'gray'
    CP.MColourScheme = 'hot'
    CP.ScaleType = 'linear'
    CP.VColourScheme = 'jet'
    CP.alpha = 0.1
    CP.auto_hide = False
    CP.axistype = 'Cube'
    CP.base_colour = (1.0,1.0,1.0)
    CP.check_masks = True
    CP.clip_alpha = 0.0
    CP.dcmax = 1.0
    CP.dcmin = 0.001
    CP.dcmmax = 100.0
    CP.dcmmin = 0.0
    CP.diff_colourrange = False
    CP.diff_mcolourrange = False
    CP.display_filename = 'DefaultDisplayFile.txt'
    CP.display_filepath = blenddir+'\\DefaultDisplayFile.txt'
    CP.dmax = 1.0
    CP.dmin = 0.001
    CP.do_headeraxes = True
    CP.do_main = True
    CP.do_second = False
    CP.do_stretch = True
    CP.doupdatescales = False
    CP.e_xy = True
    CP.e_xz = True
    CP.e_zy = True
    CP.enough_blanks = True
    CP.fits_file = '*.fits; *.FITS, *.fit; *.FIT'
    CP.fullfilename = ''
    CP.good_wcs = True
    CP.hshadingmode = 'TEXTURED'
    CP.i_xy = True
    CP.i_xz = True
    CP.i_zy = True
    CP.log_colours = False
    CP.log_mcolours = False
    CP.lower_cut_slider = 50
    CP.mainalphamode = 'MULTIPLY'
    CP.maincolourmode = 'MULTIPLY'
    CP.mdmax = 100.0
    CP.mdmin = 0.001
    CP.mode_change = False
    CP.multi_component = False
    CP.multivol_mode = 'Colour'
    CP.name = ''
    CP.primealph = 1.0
    CP.primecolr = 1.0
    CP.scaleheight = 1.0
    CP.secndalph = 1.0
    CP.secndcolr = 1.0
    CP.second_cut_slider = 95
    CP.second_fits_file = '*.fits, .FITS, .fit, .FIT'
    CP.secondalphamode = 'MULTIPLY'
    CP.secondcolourmode = 'MULTIPLY'
    CP.secondfullfilename = ''
    CP.shadingmode = 'TEXTURED'
    CP.sparse_sample = 1
    CP.upper_cut_slider = 95
    CP.use_heightfields = False
    CP.use_logs = False
    CP.use_main_textures = True
    CP.use_modal_views = True
    CP.use_mvlogs = False
    CP.velcon = 'native'
    CP.velocity_map = False
    CP.viewmode = '3D'
    CP.whichfitscut = ''
    CP.whoops = ''
    CP.missingimagesflag = False
    
    # Scene update to ensure changes are actually effected
    bpy.context.scene.update()
    

# Restore the Analysis tab
if DP.restoreanalyss == True:
    AP.ForceProjection = ''
    AP.analysis_fits_file = '*.fits; *.FITS, *.fit; *.FIT'
    AP.analysis_fullfilename = ''
    AP.axscale = 1.0
    AP.cmax = 1.0
    AP.cmin = 0.01
    AP.cmmt = 'Comments ?'
    AP.commonname = 'Inset source name here'
    AP.contour_colour = (1.0000, 1.0000, 1.0000)
    # Setting the coordinate system calls WhereAmI, which produces a warning if no FITS file is present - suppress this
    DP.nowarn = True
    AP.coordsys = 'equatorial'
    # Restore the warning messages
    DP.nowarn = False
    AP.cstp = 0.1
    AP.cthk = 0.1
    AP.dchh = 0.0
    AP.dclat = 0.0
    AP.dcmm = 0
    AP.dcss = 0.0
    AP.dorescale = False
    AP.dvce = 'xserve'
    AP.fscale = 1.0
    AP.hann = 0
    AP.hide_main_axes = False
    AP.importfile = 'blend'
    AP.importregionmethod = 0
    AP.log_maps = False
    AP.map_colours = 'gist_rainbow'
    AP.map_colourspace = 'global'
    AP.map_type = 'sdss'
    AP.mapimagefilename = ''
    AP.mapopacity = 'opaque'
    AP.mappingmode = 'actual'
    AP.maskfilename = ''
    AP.mauto = True
    AP.miriad_file = '*.mir; *.MIR'
    AP.miriad_fullfilename = ''
    AP.miriad_interact = True
    AP.mwmax = 0.0
    AP.mwmin = 0.0
    AP.name = ''
    AP.ned_fov = 0.0
    AP.ned_galaxies = False
    AP.ned_mode = 'modern'
    AP.ned_redshifts = False
    AP.ordr = -1
    AP.ortho_view = True
    AP.pauto = True
    AP.psft = True
    AP.pwmax = 0.0
    AP.pwmin = 0.0
    AP.rahh = 0
    AP.ralon = 0.0
    AP.ramm = 0
    AP.rass = 0.0
    AP.region_colour = (0.0000, 0.0000, 0.0000)
    AP.region_count = 0
    AP.region_prefix = 'Name'
    AP.region_shape = 'cuboid'
    AP.regobaxes = ''
    AP.restfreq_menu = 'hi'
    AP.restfreq_string = '1420.40575 MHz'
    AP.show_axes = False
    AP.show_cameras = False
    AP.show_fconts = False
    AP.show_fits = True
    AP.show_fmaps = False
    AP.show_iso = False
    AP.show_labels = False
    AP.show_points = False
    AP.show_renzo = False
    AP.show_sdss = False
    AP.show_vdmap = False
    AP.show_vmap = False
    AP.spectral_menu = 'felo'
    AP.thisframe = 'None'
    AP.updatelat = True
    AP.updatelon = True
    AP.updatsexc = True
    AP.wcsprint = True
    AP.wcvel = 0.0
    AP.wdth = 0
    AP.xauto = True
    AP.xmenu = 'default'
    AP.xrmax = 0.0
    AP.xrmin = 0.0
    AP.xx = 0
    AP.yauto = True
    AP.ymenu = 'point'
    AP.yrmax = 0.0
    AP.yrmin = 0.0
    AP.yy = 0
    AP.zz = 0 

    # Scene update to ensure changes are actually effected
    bpy.context.scene.update()
    
    
# Restore the Figures tab
if DP.restoredfigure == True:
    FP.animate_fits = False
    FP.annotation_colour = (0.0000, 1.0000, 0.0000)
    FP.annotation_menu = 'text'
    FP.annotation_scale = 1.0
    FP.annotation_text = 'Space monkeys !'
    FP.axes_colour = (1.0000, 1.0000, 1.0000)
    FP.back_colour = (0.0000, 0.0000, 0.0000)
    FP.cam_alt = 0.0
    FP.cam_az = 0.0
    FP.cam_fov = 100.0
    FP.cammode = 'ortho'
    FP.camtarget = 'region'
    FP.displayfiletype = 'None'
    FP.doisos = False
    FP.enable_camrotate = True
    FP.enableview = True
    FP.end_frame = 250
    FP.font_file = 'Blender internal font'
    FP.font_fullfilename = ''
    FP.frame_current = 1
    FP.frame_end = 250
    # Temporarily disable setting up camera animations, so that setting frame_rotate won't complain about missing cameras
    # (set to True at the end)
    FP.updatecam = False
    FP.frame_rotate = 0
    FP.frame_start = 1
    FP.grid_colour =(0.0000, 0.0000, 0.0000)
    FP.image_xpix = 1000
    FP.image_ypix = 1000
    FP.name = ''
    FP.preset_file = 'DefaultDisplay.txt'
    FP.preset_fullfilename = ''
    FP.preset_menu = 'screen'
    FP.regcam_scale = 1.0
    FP.render_file = 'Rotation.png'
    FP.render_fullfilename = blenddir+'\\RotationMovie\\Rotation.png'
    FP.rendermode = 'opengl'
    FP.start_frame = 1
    FP.target_shiftx = 0.0
    FP.target_shifty = 0.0
    FP.target_shiftz = 0.0
    FP.toggle_OSA = False
    FP.toggle_annotations = False
    FP.toggle_axes_select = False
    FP.toggle_grid = False
    FP.updatecam = True
    
    # Scene update to ensure changes are actually effected
    bpy.context.scene.update()
    

# Restore the Developer tab
if DP.restoredevelop == True:
    DP.allplanes = False
    DP.fullmasterfile = ''
    DP.masterfile = '*.blend'
    DP.modrun = True
    DP.name = ''
    DP.nblanks = 500
    DP.obact = False
    DP.object_name = 'Object name'
    DP.obsel = False
    DP.obstd = False
    DP.obvis = False
    DP.remblanks = False
    DP.remeveryt = False
    DP.remothers = False
    DP.restoreanalyss = False
    DP.restoredevelop = False
    DP.restoredfigure = False
    DP.restoredisplay = False
    DP.nowarn = False
    DP.restorescripts = False
    
    # Scene update to ensure changes are actually effected
    bpy.context.scene.update()