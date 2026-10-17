# Generate the specified map for the selected regions. Calls the scripts that generate each of the different map types and
# sets any other parameters they need

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal scripts imported as functions
import GetViewMode
imp.reload(GetViewMode)
from GetViewMode import getviewtype

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import CreateMapOb
imp.reload(CreateMapOb) 
from CreateMapOb import createmapobject

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props

# Get the current viewing mode, so we can restore the camera view afterwards is necessary. This is realy only needed for those
# maps which require a scene change (renzograms and axes), but it's much easier to do this for all.
currentviewmode = getviewtype()

# Disable auto-hiding script
maskchecks = CP.check_masks
CP.check_masks = False

# Disable printing the world coordinates to the terminal
AP.wcsprint = False        
    
# Make the selected region a wireframe so we can see the generated maps
bpy.ops.wireregion.button()

# Store a list of the currently selected regions. We'll use this at the end to reselect them, since operations may require
# deselecting everything
reglist = selectedregions()
# We'll also need the active object, otherwise the newly-created maps remain active even after being deselected
activeob = bpy.context.scene.objects.active 


# Make sure each region fits within the FITS file and has proper dimensions 
for ob in reglist:
    # Ensure all the selected regions only have positive scaling
    if ob.scale[0] < 0.0:
        ob.scale[0] = abs(ob.scale[0])
    if ob.scale[1] < 0.0:
        ob.scale[1] = abs(ob.scale[1])
    if ob.scale[2] < 0.0:
        ob.scale[2] = abs(ob.scale[2])
        
    # Ensure each object is within the boundaries, and if not, correct it
    safetycheck(ob)

# Possibility that the data will be stetched. We need to know this for integration range and map positioning    
stretchfac = getstretch('onlystretch')
       
# Temporarily disable the modal views script
CP.use_modal_views = False

# Set the toggles to display the component being generated
if AP.map_type == 'axes':
    AP.show_axes = True
    
if AP.map_type == 'flux' or AP.map_type == 'pflux':
    AP.show_fmaps = True
    
if AP.map_type == 'fluxcont' or AP.map_type == 'pfluxc':
    AP.show_fconts = True
    
if AP.map_type == 'renzo':
    AP.show_renzo = True
    
if AP.map_type == 'velocity':
    AP.show_vmap = True
    
if AP.map_type == 'disp':
    AP.show_vdmap = True
    
if AP.map_type == 'sdss':
    AP.show_sdss = True
    
if AP.map_type == 'iso' or AP.map_type == 'iso_seg':
    AP.show_iso = True

# It's essential that the max value > min value, otherwise we can get access violations which cause a crash to desktop. Only 
# need to do this check for data which uses these values. Since the scripts for each map tend to clear the screen, set the 
# error trap here, and then use this to print out a warning message at the end.
minmaxerror = False
if AP.cmax <= AP.cmin and AP.map_type != 'axes' and AP.map_type != 'sdss' and AP.map_type != 'renzo':
    minmaxerror = True
    AP.cmax = AP.cmin + 1.0



# CREATE MAPS  
# Category 1 : maps generated from the FITS data; integrated flux, velocity, velocity dispersion
# Wrappers for other scripts to generate the images and load them
# Integrated flux map
if AP.map_type == 'flux':
    for thisob in reglist:
        # Set a Blender parameter to hold the object, so the main script can access it
        AP.regobaxes = thisob.name
        exec(bpy.data.texts['MakeMap_Flux.py'].as_string())
        
        # The Map script creates the flux image, saves it as a PNG, and sets the file path. We now open this as a Blender 
        # image
        img = bpy.data.images.load(AP.mapimagefilename)
        # Create the object/material and give it the necessary image
        createmapobject(thisob, 'flux', img)
    
    print('Done !') 
   
   
# Peak flux map
if AP.map_type == 'pflux':
    for thisob in reglist:
        # Set a Blender parameter to hold the object, so the main script can access it
        AP.regobaxes = thisob.name
        exec(bpy.data.texts['MakeMap_PeakFlux.py'].as_string())
        
        # The Map script creates the flux image, saves it as a PNG, and sets the file path. We now open this as a Blender 
        # image
        img = bpy.data.images.load(AP.mapimagefilename)
        # Create the object/material and give it the necessary image
        createmapobject(thisob, 'pflux', img)
    
    print('Done !')        


# Velocity map        
if AP.map_type == 'velocity':
    for thisob in reglist:
        # Set a Blender parameter to hold the object, so the main script can access it
        AP.regobaxes = thisob.name
        
        # The velocity map script gets the velocity from the channels, which it retrieves via the cursor position, so first 
        # ensure the cursor is within the cube by calling the Centre Cursor operator
        bpy.ops.centrecursor.button()
        
        # Now we can run the map-making script
        exec(bpy.data.texts['MakeMap_Velocity.py'].as_string())
        
        # The Map script creates the flux image, saves it as a PNG, and sets the file path. We now open this as a Blender 
        # image
        img = bpy.data.images.load(AP.mapimagefilename)
        # Create the object/material and give it the necessary image
        createmapobject(thisob, 'velocity', img)
    
    print('Done !')


# Velocity dispersion map    
if AP.map_type == 'disp':
    for thisob in reglist:
        # Set a Blender parameter to hold the object, so the main script can access it
        AP.regobaxes = thisob.name
        
        # The velocity map script gets the velocity from the channels, which it retrieves via the cursor position, so first 
        # ensure the cursor is within the cube by calling the Centre Cursor operator
        bpy.ops.centrecursor.button()
        
        # Now we can run the map-making script
        exec(bpy.data.texts['MakeMap_VelDisp.py'].as_string())
        
        # The Map script creates the flux image, saves it as a PNG, and sets the file path. We now open this as a Blender 
        # image
        img = bpy.data.images.load(AP.mapimagefilename)
        # Create the object/material and give it the necessary image
        createmapobject(thisob, 'disp', img)
    
    print('Done !')            
                      
        
# Category 2 : contours generated from the FITS data; renzograms, isosurfaces, flux contours
# Even simpler than category one - other scripts fully handle mesh creation
# Flux contours
if AP.map_type == 'fluxcont':
    for thisob in reglist:
        # Set a Blender parameter to hold the object, so the main script can access it
        AP.regobaxes = thisob.name

        # Run the contour-plotting script
        exec(bpy.data.texts['MakeMap_FluxContours.py'].as_string())


if AP.map_type == 'pfluxc':
    for thisob in reglist:
        # Set a Blender parameter to hold the object, so the main script can access it
        AP.regobaxes = thisob.name

        # Run the contour-plotting script
        exec(bpy.data.texts['MakeMap_PeakFluxContours.py'].as_string())                
        

# Isosurfaces - script handles the region selection process        
if AP.map_type == 'iso' or AP.map_type == 'iso_seg':
    exec(bpy.data.texts['GenerateIsos.py'].as_string())
    
    
# Renzograms
if AP.map_type == 'renzo':
    for thisob in reglist:
        # Set a Blender parameter to hold the object, so the main script can access it
        AP.regobaxes = thisob.name

        # Run the renzogram-plotting script
        exec(bpy.data.texts['MakeMap_Renzo.py'].as_string())
      
      
# Category 3 : maps created by external data
# SDSS
if AP.map_type == 'sdss':
    for thisob in reglist:
        # Set a Blender parameter to hold the object, so the main script can access it
        AP.regobaxes = thisob.name
        exec(bpy.data.texts['MakeMap_SDSS.py'].as_string())
        
        # The Map script retrieves the SDSS image file, saves it, and sets the file path. We now open this as a Blender image
        img = bpy.data.images.load(AP.mapimagefilename)
        # Create the object/material and give it the necessary image
        createmapobject(thisob, 'sdss', img)
                       

# Category 4 : axes. Try the WCS axes script first. This sets another parameter if it was unsuccessful, so we can then run the
# pixel axes script instead.        
if AP.map_type == 'axes':
    for thisob in reglist:
        # Set the axis plotting mode to use objects rather than the whole cube (one script handles both objects and the whole
        # cube)
        CP.axistype = 'Object'
        
        # Set the object name the axes plotting script will use. We have to use a name rather than the object itself, since
        # there's no property type for a Blender object
        AP.regobaxes = thisob.name
        
        # Run the axes plotting script
        print('Attempting to generate WCS axes using specified velocity system...')
        # Check the FITS header is indeed valid
        exec(bpy.data.texts['CheckFITSHeader.py'].as_string())                
        if AP.spectral_menu != 'pix' and CP.good_wcs == True:
            exec(bpy.data.texts['RealAxes.py'].as_string())
        
        # The script also checks if the data range is within the plotting limits. If it didn't work, use pixels instead of WCS 
        # (or if the user explicitly requested pixel coordinates)
        if CP.good_wcs == False or AP.spectral_menu == 'pix':
            print('WCS absent or unuseable, or user requested pixel coordinates. Reverting to pixel axes...')
            exec(bpy.data.texts['FakeAxes.py'].as_string())
        
        # Restore axis type to the whole cube, just to be on the safe side    
        CP.axistype = 'Cube'
            
        print('Done !')       


# Run the script to set the transparency settings
exec(bpy.data.texts['MakeMap_Transparency.py'].as_string())


# If necessary, print out a warning about the min/max values
if minmaxerror == True:
    print()
    print('WARNING ! Maximum value has been increased as it must exceed the mininum value, otherwise this risks')
    print('a crash to desktop.')
    popup('DATA RANGE ERROR', 'WARNING - max value increased to exceed min, see console') 
       
# Deselect everything, then reselect the regions we had initially
bpy.ops.object.select_all(action='DESELECT')
for ob in reglist:
    ob.select = True
    
# Restore the active object
bpy.context.scene.objects.active = activeob         

# Restore mask hiding script
CP.check_masks = maskchecks

# Re-enable printing the world coordinates to the terminal
AP.wcsprint = True        

# If we were originally in camera mode, swtich back to this now
if currentviewmode == 'CAMERA':
    viewfromcamera()
                          
# Re-enable modal views
bpy.data.scenes['Blender Data'].custom_props.use_modal_views = True