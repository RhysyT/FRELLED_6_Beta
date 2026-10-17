# Creates axes using WCS.

# Script executed by : GenerateRegionMapButton.py; LoadDataButton.py; RecalculateAxesButton.py

import bpy
import astropy
from astropy.io import fits as pyfits
from astropy.wcs import WCS
from astropy import units
import os
import datetime
import os
import math
from math import modf
import time
import mathutils
import spectral_cube
from spectral_cube import SpectralCube
import warnings
import imp

# Script imported as function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import GetWCSCoordType
imp.reload(GetWCSCoordType)
from GetWCSCoordType import getcoordsystype

# Suppress the stupid messages about not parsing data value or cube being Stokes
warnings.filterwarnings("ignore", message="Could not parse unit")
warnings.filterwarnings("ignore", message="Cube is a Stokes cube")

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props  

# Disable the font scale update function. This means we can set the GUI parameter within this script (once a good scale has 
# been determined) without causing the update function to recursively call this script.
CP.doupdatescales = False

# Similarly for the whole cube
AP.dorescale = False

# Change to the 2D or 3D scene
bpy.context.screen.scene = bpy.data.scenes[CP.viewmode]

# Get current scene 
scn = bpy.context.scene


# Get the desired display scene from the viewmode parameter
final_scene = bpy.data.scenes[CP.viewmode]

# Change to the 'FITS Data' scene. This is where the objects will be created. We will change back to the original scene at
# the end
bpy.context.screen.scene = bpy.data.scenes['FITS Data']
scn = bpy.context.scene

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

# Deselect everything     
bpy.ops.object.select_all(action='DESELECT')

# Temporarily disable the modal views script, so we can set the layers correctly
CP.use_modal_views = False


# Are we generating axes for the whole cube or a specific object ?
mode = CP.axistype
# 'Cube' = whole data, 'Object' = object set in an external script

# Specify which FITS file to use, based on which script called this one. Also set which layer will hold the axes objects.
if mode == 'Cube':
    fitsname = CP.fullfilename
    scnlayers = [False]*20
    scnlayers[4] = True
    scn.layers = scnlayers
    axisoblay = 4
if mode == 'Object':
    fitsname = AP.analysis_fullfilename
    scnlayers = [False]*20
    scnlayers[3] = True
    scn.layers = scnlayers
    axisoblay = 3

# Read key parameters from the header file
fitsheadname = getheadername()
fitshead = open(fitsheadname,'r')
# The NAXIS parameters will ALWAYS be in the FITS header. If they're not, the script would have crashed long before now !
for line in fitshead:
    if 'NAXIS1' in line:
        sizex = float(line.split('=')[1])
    if 'NAXIS2' in line:
        sizey = float(line.split('=')[1])    
    if 'NAXIS3' in line:
        sizez = float(line.split('=')[1])
fitshead.close()  

# Set the spectral parameters from the GUI. First the velocity convention :
velcon = AP.spectral_menu
# For consistency with later checks. Case of 'freq' does not need to be changed
if velcon == 'default':
    velcon = 'native'
if velcon == 'felo':
    velcon = 'optical'
if velcon == 'velo':
    velcon = 'radio'
if velcon == 'relat':
    velcon = 'relativistic'

# Second the rest frequency. Convert it from the GUI units to Hz for use here :
restfq = float(str(AP.restfreq_string).split(' ')[0])
restfqu = str(AP.restfreq_string).split(' ')[1]
if restfqu == 'MHz':
    restfq = restfq * 1E6
if restfqu == 'GHz':
    restfq = restfq * 1E9

# Get the size of the data
# We could do this from the ASCII file but it's easier to get from the header ASCII file is more useful for human inspection
# if things go wrong
fitsfile = pyfits.open(fitsname)
image  = fitsfile[0].data
header = fitsfile[0].header

# We'll also decide if we want to generate 3D (simple) or 2D (more complicated) axes
dmode = CP.viewmode

# Correction to velocity units - they must be in lowercase or astropy gets all prissy and starts chucking its toys out of
# the pram. Which is extra-silly because it doesn't even use this keyword !
if 'CUNIT3' in header:
    # This is probably not 100% robust but it's good enough. Convert to lower case if we have units with a division, e.g., 
    # velocities. For frequencies assume the units are suitable anyway, e.g. Hz, MHz etc.
    if '/' in fitsfile[0].header['CUNIT3']:
        fitsfile[0].header['CUNIT3'] = str(fitsfile[0].header['CUNIT3']).lower() 
        
    # Check if spectral axis is in frequency units, case-independent
    if 'hz' in fitsfile[0].header['CUNIT3'].lower():
        # If it is indeed of Hz, check it is exactly equal to Hz. Spectral-cube does not process anything else correctly so
        # the user will have to correct the header themselves (could in principle do this here though, to be implemented in
        # a future version)
        if fitsfile[0].header['CUNIT3'] != 'Hz':
            print('ERROR - BAD UNITS FOR SPECTRAL AXIS !')
            print('Cube has a spectral axis in frequency units. This requires the "CUNIT3"')
            print('keyword in the header to be exactly "Hz" and nothing else. Please use')
            print('the "AGESCleaning.py" script provided to correct the keyword value.')
            raise Exception('BAD SPECTRAL AXIS UNITS')

# Convert CDN convention to CDELTN, since astropy/spectral-cube don't understand the CDN notation
if 'CD1_1' in header :
    fitsfile[0].header['CDELT1'] = fitsfile[0].header['CD1_1']
    del header['CD1_1']
if 'CD2_2' in header :
    fitsfile[0].header['CDELT2'] = fitsfile[0].header['CD2_2']
    del header['CD2_2']    
if 'CD3_3' in header :
    fitsfile[0].header['CDELT3'] = fitsfile[0].header['CD3_3']
    del header['CD3_3']
    
# Possibility that the rest frequency wasn't found from the header, if so, manually set it from the GUI
if 'RESTFREQ' not in header and 'RESTFRQ' not in header and 'FREQ0' not in header :
    rfq = AP.restfreq_string
    rfq_value = float(rfq.split(' ')[0])
    rfq_units = rfq.split(' ')[1]
    
    if rfq_units == 'MHz':
        rfq_value = rfq_value * 1E6
    if rfq_units == 'GHz':
        rfq_value = rfq_value * 1E9
        
    fitsfile[0].header['RESTFREQ'] = rfq_value    
     
# Spectral-cube does not properly handle non-linear velocity axes, e.g. where the channel width is constant in frequency 
# rather than velocity. But it can handle the conversion from frequency (which is linear) to anything else just fine. So what
# we have to do is first read in the cube with the spectral-cube module, and then do the appropriate conversions.
scube = SpectralCube.read(fitsfile)

# Before conversion to frequency, which need to determine the native spectal axis type to use, if the user wants to use that
# setting
# We have to do this now because when doing the frequency conversion we have to override the FITS header keywords
if velcon == 'native': 
    nativeunit = str(scube.spectral_axis.unit)
    # If velocity, set to use optical convention. Everything else can then proceed as below. Not sure how to work out the
    # true native convention of a file, though the user can manually set it in the Analysis menu anyway.
    if 'm / s' in nativeunit:
        velcon = 'optical'
        AP.spectral_menu = 'felo'
    # If frequency, then we need to determine the spectral axis range to see if MHz or GHz would be more sensible
    if 'Hz' in nativeunit:
        AP.spectral_menu = 'freq'
        wx1, wy1, wz1 = cubewcs.wcs_pix2world(0,0,zoffset/nstretchfac,0)
        wx2, wy2, wz2 = cubewcs.wcs_pix2world(0,0,(zoffset+sizez)/nstretchfac,0)
        surange = abs(wz1-wz2)
        # Use MHz if range below 10 GHz, or GHz if greater than 10 GHz
        if surange < 10E9:
            restfqu = 'MHz' # velcon
        if surange >= 10E9:
            restfqu = 'GHz' # velcon

# Convert the spectral axis to frequency. Unlike other conversions we just need to specify the units for this :
fcube = scube.with_spectral_unit(units.Hz)
# Update the header values in the FITS file in memory, using the new (frequency) values that spectral-cube has created :
# (By setting "fitsfile[0]" directly, we ensure the changes happen to the file loaded into memory. We don't need to alter the
# file itself or save a new copy)
fitsfile[0].header['CRVAL3'] = fcube.wcs.wcs.crval[2]
fitsfile[0].header['CDELT3'] = fcube.wcs.wcs.cdelt[2]
fitsfile[0].header['CTYPE3'] = fcube.wcs.wcs.ctype[2]
if 'CUNIT3' in header:
    fitsfile[0].header['CUNIT3'] = 'Hz'

# Re-read into spectral-cube with the updated header parameters
scube = SpectralCube.read(fitsfile) 

# We now need to determine the dimensions of the object/cube in Blender units, accounting for the optional stretching. We
# need these for plotting the axes.
# Stretching scales the data so that the Z-axis is equal to the X axis.
# If we're plotting the axes for the whole cube, we'll need to apply this to most WCS operations. But if we're using an
# object, we'll only need it when calculating velocity values.
# We also need the opposite factors when calculating velocity values as a function of channel - no stretching must be applied
# to the cube values, but regions must be corrected.
gstretchfac = 1.0   # Global
lstretchfac = 1.0   # Local
nstretchfac = 1.0   # Reverse
cubestretch = CP.do_stretch
if cubestretch == True:
    if mode == 'Cube':
        gstretchfac = sizex/sizez
        lstretchfac = sizex/sizez
        nstretchfac = 1.0
    if mode == 'Object':
        gstretchfac = sizex/sizez
        lstretchfac = 1.0
        nstretchfac = sizex/sizez
        

# If we're using the whole cube, the origin will be at 0.
xoffset = 0.0
yoffset = 0.0
zoffset = 0.0

# If we're using an object, the origin will be offset. The mininum and maxmimum positions are used when determining the
# limits and where to place the ticks.
if mode == 'Object':
    ob = bpy.data.objects[AP.regobaxes] # Object is specified in the Analysis tab
    obname = ob.name
    sizex = ob.dimensions[0]
    sizey = ob.dimensions[2]
    sizez = ob.dimensions[1]    # Channels
    
    xoffset = ob.location[0] - (sizex/2.0)
    yoffset = ob.location[2] - (sizey/2.0)
    zoffset = ob.location[1] - (sizez/2.0)

    
# Now that the cube header has been modified and the dimensions determined, we can load it into the spectral-cube tool, which
# lets us convert to the velocity convention of choice.
# BEWARE ! Spectral-cube lets us convert the velocity axes freely between optical/radio velocity, and frequency (possibly 
# more as well). This works correctly.
# However, while we can state which units we want(km/s, MHz, etc.), this ONLY affects the spectral_axis parameter. This is 
# useful for finding limits but not much else. When we come to get values for specific pixels, remember that the astropy tool
# works in the NATIVE UNITS OF THE FILE, not the spectral-cube units !
# scube = SpectralCube.read(fitsfile)
# DEPRECATED. Preserved above for information. DO NOT read in scube again here, this overrides the changes made and then the
# axes will be wrong.


# In the case the velocity convention has been explicitly specified, we can set everything we need right away
if velcon == 'optical':
    vcube = scube.with_spectral_unit(units.km / units.s, velocity_convention='optical', rest_value=restfq * units.Hz)
    vunit = 1000.0
if velcon == 'radio':
    vcube = scube.with_spectral_unit(units.km / units.s, velocity_convention='radio', rest_value=restfq * units.Hz)
    vunit = 1000.0
if velcon == 'relativistic':
    vcube = scube.with_spectral_unit(units.km / units.s, velocity_convention='relativistic', rest_value=restfq * units.Hz)
    vunit = 1000.0    
    
# For frequency, velocity_convention doesn't matter but must still be specified
if velcon == 'freq':
    if restfqu == 'KHz': # velcon
        vcube = scube.with_spectral_unit(units.KHz, velocity_convention='optical', rest_value=restfq * units.Hz)
        vunit = 1000.0    
    if restfqu == 'MHz': # velcon
        vcube = scube.with_spectral_unit(units.MHz, velocity_convention='optical', rest_value=restfq * units.Hz)
        vunit = 1000000.0
    if restfqu == 'GHz': # velcon
        vcube = scube.with_spectral_unit(units.GHz, velocity_convention='optical', rest_value=restfq * units.Hz)
        vunit = 1000000000.0 

    
# If we're using an object, we'll want to create an outline of the same pixel dimensions as the object itself. We'll only
# want to use the stretch factor to correct for the velocity calculation.
# Default region name, used as a prefix for all created axes objects
regname = dmode+'WholeCubeAxes_'    # Viewing mode (2D or 3D) so that can create different objects in different scenes
if mode == 'Object':
    regname = dmode+ob.name+'Axes_'
    print('Generating axes for',ob.name,'...')

        
# Delete any existing axes objects in the target scene (should have called this "regaxesname" to avoid confusion but oh well)
bpy.context.screen.scene = final_scene
obs = bpy.data.objects
for ob in obs:
    if regname in ob.name:
        if ob in bpy.context.scene.objects[:]:
            obs.remove(ob,do_unlink=True)


# Back to the FITS Data scene            
bpy.context.screen.scene = bpy.data.scenes['FITS Data']
        
# Note we can use bpy.data.objects.get(objectname) to check if the object exists. This either returns the object itself, or 
# None if it doesn't exist.



# CREATE MAIN OUTLINE
# For now we'll just create a wire mesh as this is the simplest thing to do.
# An alternative would be to use a wireframe modifier (note : this requires the mesh to have scaling applied).
    
# Create a cube at the centre of the data, stretched appropriately. This automatically deselects everything else. Object will
# be created at the cursor location and repositioned later.
bpy.ops.mesh.primitive_cube_add()

ob = bpy.context.selected_objects[0]

ob.name = regname+'Outline'

# Ensure only the axes layer is active. This is where we'll place the axes stuff. This layer needs to be active otherwise
# editing operations will not work - Blender is unreliable at updating invisible objects
scnlayers = scn.layers
scnlayers[axisoblay] = True         # Display the axes layer
scn.layers = scnlayers

# Get mesh data
me = ob.data

# Get faces to delete (unfortunately the [:] syntax does not work for the selection operation so we have to iterate over all)
for i in range(0, len(me.polygons[:])):
    me.polygons[i].select = True

# Go into edit mode
bpy.ops.object.mode_set(mode = 'EDIT')

# Delete all the faces
bpy.ops.mesh.delete(type='ONLY_FACE')

# Back to object mode
bpy.ops.object.mode_set(mode = 'OBJECT')

# Put the object on only the axes layer
oblayers = [False]*20
oblayers[axisoblay] = True
ob.layers = oblayers

# Check if the axes material exists and if not, create it
if bpy.data.materials.get('AxesWire') is not None:
    mat = bpy.data.materials['AxesWire']
else:
    mat = bpy.data.materials.new(name='AxesWire')
    mat.use_shadeless = True
    mat.diffuse_color = bpy.data.scenes['Blender Data'].figures_props.axes_colour
    mat.type = 'WIRE'
    
# Also set the Blender 3D display colour for wireframes. Although this is set in the Figures script, the "load images" button
# also runs the display script, which sets this to a default. But by the time this script is run, the axes_colour parameter
# will have been set
bpy.context.user_preferences.themes['Default'].view_3d.wire = bpy.data.scenes['Blender Data'].figures_props.axes_colour
    
# Assign the wire material to the main axis grid
ob.data.materials.append(mat)

# Make sure it's actually shown as a wireframe
ob.show_wire = True

# Position and scale the grid
ob.location[0] = sizex/2.0 + xoffset
ob.location[1] = sizez/2.0*lstretchfac + zoffset
ob.location[2] = sizey/2.0 + yoffset

ob.scale[0] = sizex/2.0
ob.scale[1] = sizez/2.0*lstretchfac
ob.scale[2] = sizey/2.0

# Make unselectable
ob.hide_select = True

# Deselect everything     
bpy.ops.object.select_all(action='DESELECT')



# CONVERT DECIMAL TO SEXIGESIMAL
def sexconv(deg):
    global datetime, modf
    # Convert using datetime module to sexigesmial format. Only use the fractional part, since the module is designed for
    # time and will return values in days if the "hours" are over 24.
    dfdeg = str(datetime.timedelta(hours=modf(deg)[0]))
    
    # All we need to do is replace the first part of the value with the integer from the orignal. Since we gave a fractional
    # value above, the format will always be identical (0:XX:XX). This means we can split the string by character position.
    fdeg = str(int(modf(deg)[1]))+':'+dfdeg[2:]
    
    return fdeg
     


# CALCULATE TICK PIXEL POSITIONS
# Modular code so can be done for RA, Dec, minor, major ticks without duplicating code
# One WCS for sky positions, one for velocities
filewcs = WCS(fitsfile[0].header, translate_units='s').celestial
cubewcs = vcube.wcs

# Helpful to have coordinate units so we can work with them directly instead of having to convert to degrees the whole time
minute = 1.0/60.0
second = 1.0/3600.0


# Get the minimum and maximum x and y WCS values. We'll use these to figure out the tick interval later on
def limits():
    # WCS syntax is to take input coordinates plus an origin (don't really know what that is exactly, but calling it zero 
    # works)
    # Remembering that RA increases to the LEFT
    global filewcs, cubewcs, xoffset, yoffset, zoffset, sizex, sizey, sizez, vunit
    global nstretchfac
    maxlon, minlat = filewcs.all_pix2world(xoffset,yoffset,0)
    minlon, maxlat = filewcs.all_pix2world(sizex+xoffset,sizey+yoffset,0)

    # Values returned are, for some reason, arrays, so convert them to floats.
    minlat = float(minlat)
    maxlat = float(maxlat)
    minlon = float(minlon)
    maxlon = float(maxlon)

    # Now the velocity axis. Get the world values at the extreme channel values.
    # Format xpix, ypix, zpix, count from 0 or 1
    # Could modify to account for 4-axis cubes as well (x, y, z, i)-(x, y, z, i, o)
    wx1, wy1, wz1 = cubewcs.wcs_pix2world(0,0,zoffset/nstretchfac,0)
    wx2, wy2, wz2 = cubewcs.wcs_pix2world(0,0,(zoffset+sizez)/nstretchfac,0)
    vmin = min(wz1,wz2)/vunit
    vmax = max(wz1,wz2)/vunit
    # nstretch avoids stretching the whole cube (values are in original channel numbers), removes stretching for regions
    # (values are in stretched pixels)

    return minlon, maxlon, minlat, maxlat, vmin, vmax
    
    


# Set the minor and major tick intervals in WCS units. Use increments of 1, 5, 10, and 30 units.
# Try to have at least 2-3 major ticks but not more than 10, except in extremes.
# Will need to extend limits to very large values to deal with velocities !
def setticks(coordrange):
    global minute
    global second
       
    # Extremes : script will not proceed any further, and revert to using pixel coordinates
    if coordrange >=100000.0:
        CP.good_wcs = False

    if coordrange <= (2.0*second):
        CP.good_wcs = False    
      
    # Really large data generally only used for velocity data
    if coordrange >=50000.0 and coordrange <100000.0:
        majstep = 10000.0
        minstep = 1000.0     
    
    if coordrange >=10000.0 and coordrange <50000.0:
        majstep = 5000.0
        minstep = 500.0 

    if coordrange >=5000.0 and coordrange <10000.0:
        majstep = 1000.0
        minstep = 100.0 
    
    if coordrange >=1500.0 and coordrange <5000.0:
        majstep = 500.0
        minstep = 50.0 
    
    if coordrange >=500.0 and coordrange <1500.0:
        majstep = 200.0
        minstep = 25.0   
    
    if coordrange >=300.0 and coordrange <500.0:
        majstep = 100.0
        minstep = 10.0
    
    if coordrange >=100.0 and coordrange <300.0:
        majstep = 50.0
        minstep = 5.0
       
    # Very large data - tens of degrees
    if coordrange >= 50.0 and coordrange < 100:
        majstep = 10.0
        minstep = 5.0      
    if coordrange >= 11.0 and coordrange <=50:  # 11 just to ensure at least 2 major
        majstep = 5.0
        minstep = 1.0
        
    # Modest data - a few degrees
    if coordrange >= 3.0 and coordrange < 11.0:
        majstep = 1.0
        minstep = 10.0*minute 
    if coordrange >= 1.0 and coordrange < 3.0:
        majstep = 30.0*minute   
        minstep = 5.0*minute
    
    # Small cubes    
    if coordrange >= (30.0*minute) and coordrange < 1.0:
        majstep = 10.0*minute
        minstep = 1.0*minute
    if coordrange >= (15.0*minute) and coordrange < (30.0*minute):
        majstep = 5.0*minute
        minstep = 1.0*minute
    if coordrange >= (3.0*minute) and coordrange < (15.0*minute):
        majstep = 1.0*minute
        minstep = 10.0*second
         
    # Tiny cubes
    if coordrange >= (1.0*minute) and coordrange < (3.0*minute):
        majstep = 30.0*second
        minstep = 5.0*second 
    if coordrange >= (30.0*second) and coordrange < (1.0*minute):
        majstep = 10.0*second
        minstep = 2.0*second
    if coordrange >= (10.0*second) and coordrange < (30.0*second):
        majstep = 5.0*second
        minstep = 1.0*second 
    if coordrange >= (2.0*second) and coordrange < (10.0*second):
        majstep = 1.0*second
        minstep = 0.5*second 
             
    # Cubes smaller than this will be excluded from this script at a higher level, as it makes more sense for them to use
    # pixel values instead of WCS.
        
    return majstep, minstep



# Create lists of the tick WCS values. We'll use these to both write the labels and figure out pixel positions.
def wcsticklist(minpos, maxpos, posminstep, posmajstep):
    minticklist = []
    majticklist = []
    
    currentpos = minpos
    
    # Starting at the minimum tick position, increase by the step size and test each position to see if it's a minor or major
    # tick. Thus we create two lists of unique values.
    while currentpos <= maxpos:
        # Set tick type to be minor by default since that's what we rounded to to get the first value (and the check will
        # remove it from the major list if necessary anyway)
        ticktype = 'Minor'
        
        # Round current position position of nearest major value (remember this will also be at the same place as a minor
        # tick)
        roundedpos = posmajstep * round(float(currentpos)/posmajstep)
        
        # If the actual and rounded positions agree (to within a high tolerance), then we know the current position is that
        # of a major tick. Otherwise do nothing (since default type is minor).
        if abs(currentpos-roundedpos) <= (posminstep*0.001):
            ticktype = 'Major'
        
        # Now we round the current position to that of the nearest minor tick, to try and avoid problems with the WCS 
        # sexigesimal conversion when slightly below the true values (e.g. 28.999 becomes 28:00:00)
        croundedpos = posminstep * round(float(currentpos)/posminstep)  
        
        # Add the tick position to the appropriate list
        if ticktype == 'Major':
            majticklist.append(croundedpos)
        
        if ticktype == 'Minor':
            minticklist.append(croundedpos)
     
        # Go to the next tick. Use the rounded current position for extra safety
        currentpos = croundedpos + posminstep
               
    return minticklist, majticklist
    
    

# Create lists of the tick pixel positions. These will be used for drawing the ticks themselves.
def pixticklist(maxpix,xpixstep,ypixstep,poslist,coord,mainormirror):
    pixllist = []
    global gstretchfac
    
    # Procedure to calculate sky position is different from the velocity calculation, though the required output is identical.
    #  We can calculate the channel corresponding to a velocity directly, so this is trivial.
    if coord == 'velocity':
        # Get reference position as centre of cube, using celestial axes. Astropy can have problems if the cursor happens to
        # be too far outside the cube, but inside is fine - the centre is a natural (though arbitrary) position to use
        reflon, reflat = filewcs.all_pix2world(sizex/2.0,sizey/2.0,0)
        
        for vel in poslist:
            # Astropy works on native units of cube (e.g. m/s, Hz), whereas the tick positions will generally be in scaled
            # units (km/s, MHz), so convert them back
            velc = vel*vunit
            wx, wy, wz = cubewcs.wcs_world2pix(reflon,reflat,velc,0)
            pixllist.append(wz*gstretchfac)
            
            
    # Calculating positions of sky coordinates is more complicated, since the world coordinates are not Cartesian. There's
    # probably a better method, but this one works by adaptively iterating over the pixels until it finds one within some
    # tolerance of the required position.
    if coord == 'RA' or coord == 'Dec':
        for wcspos in poslist:
            # If doing the main part of the axes, set the initial x and y pixels to be zero plus any offset
            if mainormirror == 'main':
                xpix = xoffset
                ypix = yoffset
            # If doing the mirror part, also add the size of the axes, depending on which coordinate we're doing
            if mainormirror == 'mirror':
                # Top
                if coord == 'RA':
                    xpix = xoffset
                    ypix = yoffset + sizey 
                # Right
                if coord == 'Dec':
                    xpix = xoffset + sizex
                    ypix = yoffset                 
                                        
            # Set the local step factors. These will be altered when we're close to a tick and need to increase precision, or
            # when we've already found a tick and want to skip the rest of the loop
            lxpixstep = xpixstep
            lypixstep = ypixstep     
            
            # To minimise checks on which axis we're using, use an indpendent parameter of pixel value
            if coord == 'RA':
                cpix = xoffset
            if coord == 'Dec':
                cpix = yoffset
            
            # Search will begin using the supplied pixel steps and reduce or increase them, as appropriate, by a specified
            # factor    
            reflevel = 0      # Refinement level
            reffact  = 2.0    # Factor to adjust step size
            # We will only use 1 refinement level, there's no point going nuts with this
                           
            while cpix < maxpix:         
                # Get the current RA and Dec
                cr, cd = filewcs.all_pix2world(xpix,ypix,0)
                                      
                # Get the next RA and Dec. Either the x or y step value will be zero so only one actually increases at a time
                nr, nd = filewcs.all_pix2world(xpix+lxpixstep,ypix+lypixstep,0)
                            
                # Set which coordinates to compare, according to which axis we're examining. Also set the pixel step for the
                # next test.
                if coord == 'RA':
                    cnow = cr
                    cnxt = nr
                    pstp = lxpixstep
                
                if coord == 'Dec':
                    cnow = cd
                    cnxt = nd
                    pstp = lypixstep
                    
                    
                # If the current coordinate exactly equals the desired world coordinate, then we've found our pixel. Unlikely
                # but possible.
                if cnow == wcspos:
                    pixllist.append(cpix)
                    # Set the current pixel to exceed the limit, thereby ending the loop
                    cpix = maxpix*2.0
                
                # Much more likely, the desired coordinate will lie somewhere between the current and next values.
                # First check works for declination (increases with y pixel), second for RA (decreases with x pixel) under
                # normal conditions, 
                # Third is for special case of midnight discontinuity. Here both the target and current value must subtract 
                # to give a negative value, which ordinarily can't happen as RA will be continually decreasing with pixel
                # Use 0.1 arcsecond as a tolerance for zero (much smaller than currently allowed axes range)
                #  DECLINATION                                                    NORMAL RA                                                                                    RA MIDNIGHT DISCONTINUITY
                if (coord == 'Dec' and ((cnow < wcspos) and (cnxt > wcspos))) or (coord == 'RA' and (abs(wcspos) > (0.1/3600.0)) and ((cnow > wcspos) and (cnxt < wcspos))) or (coord == 'RA' and (abs(wcspos) < (0.1/3600.0)) and (cnow-cnxt < 0.0)):
                    # If we've already increased the refinement level, then we've found our tick position as accurately as we
                    # need.
                    if reflevel == 1:
                        pixllist.append((cpix+cpix+pstp)/2.0)
                        # Set the current pixel to exceed the limit, thereby ending the loop
                        cpix = maxpix*2.0
                    
                    # If we haven't increased the precision of the search, do so now.
                    # Don't add to the list because we'll want to continue checking with the new precision.
                    if reflevel == 0:
                        lxpixstep = lxpixstep / reffact
                        lypixstep = lypixstep / reffact
                        pstp = pstp / reffact
                        reflevel = 1
                        
                        # There's a small chance the next pixel at the new refinement level will already have overshot the
                        # coordinate we're looking for. So decrease the current pixel by the appropriate value.
                        cpix = cpix - pstp
                        if coord == 'RA':
                            xpix = xpix - lxpixstep
                        if coord == 'Dec':
                            ypix = ypix - lypixstep
                    
                
                # Can be very slow - not sure why. Doesn't create a huge amount of objects or verticies or have lots of slow
                # calculations to do. 
                
                # Check the next pixel. Could break out of the while loop if the pixel has already been found but this is
                # computationally dirt cheap anyway.
                xpix = xpix + lxpixstep
                ypix = ypix + lypixstep
                cpix = cpix + pstp
            
                  
    return pixllist


# Draw the ticks as short lines. This one draws the ticks for the main part of the axes, the front left lower section. For
# accuracy, ticks are calculated indpendently along each axis, hence it's more convenient to have two different routines to
# draw the ticks (see drawmirrorticks below)
def drawticks(ticpixpos, coord, name, ticksize):
    global dmode, lstretchfac, regname, mat, scn
     
    for pixpos in ticpixpos:
        # Create a new mesh
        me = bpy.data.meshes.new(name)

        # Create a list of vertices and faces
        verts = []
        faces = []
        
        if coord == 'Dec':
            for i in range(len(ticpixpos)):
                # Do each axis plus extension, such that the extension is one higher in vertex index than its axial
                # counterpart. This makes it very easy to join them up later.

                # Front left, extension
                verts.append((xoffset, zoffset, ticpixpos[i]))
                verts.append((xoffset-ticksize, zoffset, ticpixpos[i]))
                # Extra extension in 2D
                if dmode == '2D':
                    verts.append((xoffset, zoffset-ticksize, ticpixpos[i]))
                                               
                # Back left, extension
                verts.append((xoffset, zoffset+(lstretchfac*sizez), ticpixpos[i]))
                verts.append((xoffset-ticksize, zoffset+(lstretchfac*sizez), ticpixpos[i]))
                if dmode == '2D':
                    verts.append((xoffset, zoffset+(lstretchfac*sizez)+ticksize, ticpixpos[i]))
                
    
        if coord == 'RA':
            for i in range(len(ticpixpos)):
                # Front bottom, extension
                verts.append((ticpixpos[i], zoffset, yoffset))
                verts.append((ticpixpos[i], zoffset, yoffset-ticksize))
                if dmode == '2D':
                    verts.append((ticpixpos[i], zoffset-ticksize, yoffset))
                               
                # Back bottom, extension
                verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac), yoffset))
                verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac), yoffset-ticksize))
                if dmode == '2D':
                    verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac)+ticksize, yoffset))

    # Now create the faces. The extension vertex is always one higher than its axial counterpart.
    i = 0   # Vertex index
    while i < len(verts)-2:
        faces.append([i,i+1])
        # In 3D mode, no more faces to add, just go on to the next vertex
        if dmode == '3D':
            i = i + 2
        # In 2D mode, add the additional face and skip one extra vertex
        if dmode == '2D':
            faces.append([i,i+2])
            i = i + 3
                    
    # Create the mesh. Syntax is verts list, edge list, face list        
    me.from_pydata(verts, faces, faces)
  
    # Create the object
    ob = bpy.data.objects.new(regname+name, me)
    
    # Give it the white wireframe material we retrieved/created earlier
    ob.data.materials.append(mat)
    
    # Make sure the object is displayed in realtime as a wireframe
    ob.show_wire = True
        
    # Link the object to the scene
    scn.objects.link(ob)
    
    # Make unselectable
    ob.hide_select = True
                

# Draw the velocity ticks. Simpler than the other coordinates as the velocity should be independent of spatial coordinates, 
# so this calculates all ticks for all sections of the axes
def drawvelticks(ticpixpos, name, ticksize):
    global dmode, lstretchfac, regname, mat, scn
     
    for pixpos in ticpixpos:
        # Create a new mesh
        me = bpy.data.meshes.new(name)

        # Create a list of vertices and faces
        verts = []
        faces = []
        
        # Unlike in the pixel axes case, we've aleady accounted for the possible stretching in the pixel coordinate 
        # calculation, so we can just use the pixels directly.
        for i in range(len(ticpixpos)):
            tpos = ticpixpos[i]# * gstretchfac

            # Bottom left, extension
            verts.append((xoffset, tpos, yoffset))
            verts.append((xoffset-ticksize, tpos, yoffset))
            if dmode == '2D':
                verts.append((xoffset,tpos,yoffset-ticksize))
            
            # Bottom right, extension
            verts.append((sizex+xoffset, tpos, yoffset)) 
            verts.append((sizex+xoffset+ticksize, tpos, yoffset))
            if dmode == '2D':
                verts.append((sizex+xoffset,tpos,yoffset-ticksize))
            
            # Top left, extension
            verts.append((xoffset, tpos, sizey+yoffset))
            verts.append((xoffset-ticksize, tpos, sizey+yoffset))
            if dmode == '2D':
                verts.append((xoffset,tpos,sizey+yoffset+ticksize))
            
            # Top right, extension
            verts.append((sizex+xoffset, tpos, sizey+yoffset))
            verts.append((sizex+xoffset+ticksize, tpos, sizey+yoffset))  
            if dmode == '2D':
                verts.append((sizex+xoffset,tpos,sizey+yoffset+ticksize))             

                                                              
    # Now create the faces. The extension vertex is always one higher than its axial counterpart.
    i = 0   # Vertex index
    while i < len(verts)-2:
        faces.append([i,i+1])
        # In 3D mode, no more faces to add, just go on to the next vertex
        if dmode == '3D':
            i = i + 2
        # In 2D mode, add the additional face and skip one extra vertex
        if dmode == '2D':
            faces.append([i,i+2])
            i = i + 3
                    
    # Create the mesh. Syntax is verts list, edge list, face list        
    me.from_pydata(verts, faces, faces)
  
    # Create the object
    ob = bpy.data.objects.new(regname+name, me)
    
    # Give it the white wireframe material we retrieved/created earlier
    ob.data.materials.append(mat)
    
    # Make sure the object is displayed in realtime as a wireframe
    ob.show_wire = True
        
    # Link the object to the scene
    scn.objects.link(ob)
    
    # Make unselectable
    ob.hide_select = True
    
    
# Draw the ticks as short lines. This one draws the ticks for the remaining spatial parts of the axes, the back top right 
# sections
def drawmirrorticks(ticpixpos, coord, name, ticksize):
    global dmode, lstretchfac, regname, mat, scn
     
    for pixpos in ticpixpos:
        # Create a new mesh
        me = bpy.data.meshes.new(name)

        # Create a list of vertices and faces
        verts = []
        faces = []
        
        if coord == 'Dec':
            for i in range(len(ticpixpos)):
                # Do each axis plus extension, such that the extension is one higher in vertex index than its axial
                # counterpart. This makes it very easy to join them up later.
                              
                # Front right, extension
                verts.append((sizex+xoffset, zoffset, ticpixpos[i])) 
                verts.append((sizex+xoffset+ticksize, zoffset, ticpixpos[i]))
                if dmode == '2D':
                    verts.append((sizex+xoffset, zoffset-ticksize, ticpixpos[i]))
                               
                #Back right, extension
                verts.append((sizex+xoffset, zoffset+(lstretchfac*sizez), ticpixpos[i]))
                verts.append((sizex+xoffset+ticksize, zoffset+(lstretchfac*sizez), ticpixpos[i]))
                if dmode == '2D':
                    verts.append((sizex+xoffset, zoffset+(lstretchfac*sizez)+ticksize, ticpixpos[i]))
    
        if coord == 'RA':
            for i in range(len(ticpixpos)):                
                # Front top, extension
                verts.append((ticpixpos[i], zoffset, sizey+yoffset))
                verts.append((ticpixpos[i], zoffset, sizey+yoffset+ticksize))
                if dmode == '2D':
                    verts.append((ticpixpos[i], zoffset-ticksize, sizey+yoffset))
                                
                #Back top, extension
                verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac), sizey+yoffset))
                verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac), sizey+yoffset+ticksize))
                if dmode == '2D':
                    verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac)+ticksize, sizey+yoffset))

                                                                       
    # Now create the faces. The extension vertex is always one higher than its axial counterpart.
    i = 0   # Vertex index
    while i < len(verts)-2:
        faces.append([i,i+1])
        # In 3D mode, no more faces to add, just go on to the next vertex
        if dmode == '3D':
            i = i + 2
        # In 2D mode, add the additional face and skip one extra vertex
        if dmode == '2D':
            faces.append([i,i+2])
            i = i + 3
                    
    # Create the mesh. Syntax is verts list, edge list, face list        
    me.from_pydata(verts, faces, faces)
  
    # Create the object
    ob = bpy.data.objects.new(regname+name, me)
    
    # Give it the white wireframe material we retrieved/created earlier
    ob.data.materials.append(mat)
    
    # Make sure the object is displayed in realtime as a wireframe
    ob.show_wire = True
        
    # Link the object to the scene
    scn.objects.link(ob)
    
    # Make unselectable
    ob.hide_select = True


# Add the tick labels
# Requires : list of pixel positions, list of corresponding wcs values, coordinate type, major tick size, name of input
# region
def addlabels(ticpixpos,tickwcs,coord,mjtksz,thisregname):
    global sexconv, math, mathutils, mode, CP
    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')  
      
    # Create or retrieve the text material
    # Check if the axes material exists and if not, create it
    if bpy.data.materials.get('AxesSolid') is not None:
        mat = bpy.data.materials['AxesSolid']
    else:
        mat = bpy.data.materials.new(name='AxesSolid')
        mat.use_shadeless = True
        mat.diffuse_color = bpy.data.scenes['Blender Data'].figures_props.axes_colour
    
    
    # Create the labels       
    for i in range(len(ticpixpos)):     
        wcs = tickwcs[i]
        # Set conditions for RA
        if coord == 'RA':
            xpix = ticpixpos[i]
            ypix = yoffset
            zpix = 0.0
            labnameprefix = str(thisregname)+'RALabel_'
            wcs = wcs/15.0  # Only for equatorial coordinates !
            
        # Set conditions for Dec
        if coord == 'Dec':
            xpix = xoffset
            ypix = ticpixpos[i]
            zpix = 0.0
            labnameprefix = str(thisregname)+'DecLabel_'  
            
        # Set conditions for Vel
        if coord == 'Velocity':
            xpix = xoffset
            zpix = ticpixpos[i]
            ypix = yoffset
            labnameprefix = str(thisregname)+'VelocityLabel_'         

 
        # Create the label as a font object
        NewFontOb = bpy.data.curves.new(type="FONT",name=labnameprefix+str(i).zfill(3))
        NewLabelOb = bpy.data.objects.new(labnameprefix+str(i).zfill(3),NewFontOb)
        # Set the text displayed, in sexigesmial format for sky coordinates and reals for velocity. For RA we can just use
        # the wcs value directly
        if coord == 'RA':
            NewLabelOb.data.body = sexconv(wcs)
        # For the case of declination, we need to process the absolute value and then convert back to negative afterwards,
        # otherwise the sexconv function returns funky values and gets confused about dates and times and stuff
        if coord == 'Dec':
            coordinatestring = sexconv(abs(wcs))
            if wcs < 0.0:
                coordinatestring = '-'+coordinatestring
            NewLabelOb.data.body = coordinatestring                       
        if coord == 'Velocity':
            NewLabelOb.data.body = str(float(wcs))   
        NewLabelOb.location = (xpix,zpix,ypix)
        
        # Object must be selected and linked to scene to rest the origin
        NewLabelOb.select = True
        scn.objects.link(NewLabelOb)
        
        
        # RA ticks are created at the correct x position - we just need to make a few adjustements for aesthetics. We'll do
        # the declination ticks a bit later.
        if coord == 'RA':
            NewLabelOb.location[0] = xpix #NewLabelOb.location[0] - delta
                  
        # Set the rotation
        if coord == 'RA' or coord == 'Dec':
            NewLabelOb.rotation_euler[0] = math.radians(90.0)
        
        # Make them white
        NewLabelOb.data.materials.append(mat)
          
          
        # In the case of declination, we can already set the scale by using the RA labels (which should have already been 
        # created), or a default based on tick interval size.
        if coord == 'Dec' or coord == 'Velocity':
            # First try and get the scale of the first RA label, which should always exist
            reflabobname = str(thisregname)+'RALabel_000'
            if bpy.data.objects.get(reflabobname) is not None:
                decscale = bpy.data.objects[reflabobname].scale[0]
            # Just in case it doesn't, set the default scale to be small enough that the ticks can't overlap vertically
            if bpy.data.objects.get(reflabobname) is None:
                decscale = (sizey/2.0)/float(len(ticpixpos))
            # Apply the scaling
            NewLabelOb.scale = ((decscale, decscale, decscale))
            
            # Apparently we need to do this for the scaling to alter the object dimensions when we retrieve it in the script
            bpy.context.scene.update()
            
            # Now we've set the scale, we can shift the position according to the true dimensions.
            # First shift horizontally, by the object size + slightly more than the tick size
            decxsize = NewLabelOb.dimensions[0]
            NewLabelOb.location[0] = NewLabelOb.location[0] - decxsize - (mjtksz*1.5)
            
            # For declination, also set the vertical and channel shift
            if coord == 'Dec':   
                NewLabelOb.location[2] = NewLabelOb.location[2] - (NewLabelOb.dimensions[1]/2.0)    
                NewLabelOb.location[1] = zoffset
            
            # For velocity, we just need a (different) channel shift
            if coord == 'Velocity':
                 NewLabelOb.location[1] = NewLabelOb.location[1] - (NewLabelOb.dimensions[1]/2.0)
               
    
    # Need a scene update to ensure the label sizes can be retrieved correctly
    bpy.context.scene.update()
    
    
    # For RA, we set the scale so the labels will be a sensible distance apart
    if coord == 'RA':       
        # Once all RA labels have been created, we can set their size and adjust their vertical position. All will have very
        # similar but not quite identical dimensions, so use the first one as the standard.
        reflab = bpy.data.objects[str(thisregname)+'RALabel_000']     
        xtruesize = reflab.dimensions[0]
        
        # As long as there are at least two labels, use the interval between them to set their scale
        if len(ticpixpos) >=2:
            intsize = bpy.data.objects[str(thisregname)+'RALabel_001'].location[0] - bpy.data.objects[str(thisregname)+'RALabel_000'].location[0]
        # In the unlikely event that there's only one label, use the whole cube as the interval size
        if len(ticpixpos) <=1:
            intsize = sizex
        
        # Just to be on the safe side    
        intsize = abs(intsize)
        
        # Half the interval size seems to give nice results (found through testing, no other compelling reason to use this
        # value    
        obscale = intsize/(2.0*xtruesize)
        
        # We can now set their scale and adjust their position accordingly
        for i in range(len(ticpixpos)):
            ob = bpy.data.objects[str(thisregname)+'RALabel_'+str(i).zfill(3)]
            ob.scale = ((obscale,obscale,obscale))
            
            # As we've altered the scale we need another scene update to ensure the new values can be retrieved
            bpy.context.scene.update()

            # Horiztonal position needs to be half their x-dimension to the left, so that they'll be centred on the tick
            ob.location[0] = ticpixpos[i] - (ob.dimensions[0]/2.0)
            
            # Vertical position is given by the size of tick (and a bit more for safety) plus the vertical size of the object
            ob.location[2] = yoffset - (mjtksz*1.2) - ob.dimensions[1]
            
            # Channel position is just according to the position in the cube
            ob.location[1] = zoffset
                
    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')
    
    
    # In 2D mode, we need to create copies of all the labels rotated by 90 degrees, so that they'll be visible from all 
    # projections
    if dmode == '2D':     
        # Go through all objects and get those of the correct name
        for ob in bpy.data.objects:
            if (thisregname in ob.name) and (coord in ob.name) and ('Label' in ob.name):
                ob.select = True
        
        # Duplicate all selected objects. Also deselects the originals and selects the duplicates   
        bpy.ops.object.duplicate()
        
        # Go through all duplicated objects, rename them and set their rotation
        for ob in bpy.context.selected_objects:
            oldname = ob.name
            nameprefix = oldname.split('.001')[0]
            newname = nameprefix+'_dup'      
            ob.name = newname
            
            # Rotate around the front lower left point of the object. Code to rotate around arbitrary points without parents
            # found on the internet.
            # https://blenderartists.org/t/rotate-around-pivot-point-w-out-parenting-or-using-constraints-python-script/610342
            if coord == 'RA':
                axis = 'X'
                angle = -90.0
            if coord == 'Dec':
                axis = 'Z'
                angle = 90.0
            # Velocity cannot be rotated in the same way as it's set at a different orientation for readability. Do this 
            # manually.
            if coord == 'Velocity':
                axis = 'Y'
                angle = 0.0 # Ensures the code doesn't complain or do anything
                # Manually alter what needs altering
                ob.rotation_euler[0] = math.radians(90.0)
                ob.rotation_euler[2] = math.radians(90.0)
                ob.location[2] = yoffset - mjtksz - (ob.dimensions[1]*1.05)
                # To set the position we need to know the object number to get the original tick positon. This is contained
                # within the label number, depending on whether we're using the whole cube or just a region
                if mode == 'Cube':
                    labelindex = 2
                if mode == 'Object':
                    labelindex = 4                    
                obn = int(ob.name.split('_')[labelindex])
                ob.location[1] = ticpixpos[obn] - ob.dimensions[0]/2.0
                
            R = mathutils.Matrix.Rotation(math.radians(angle), 4, axis)
            T = mathutils.Matrix.Translation([xoffset,zoffset,yoffset])
            M = T * R * T.inverted()
            ob.location = M * ob.location
            ob.rotation_euler.rotate(M)
    
    
    # Since the velocity labels are oriented differently, they need their own special scaling, indepdently for the 3D and 2D
    #  views
    if coord == 'Velocity': 
        # Check if the first and second 3D labels overlap in their Y-axis
        vellab0 = bpy.data.objects[str(thisregname)+'VelocityLabel_000']
        vellab1 = bpy.data.objects[str(thisregname)+'VelocityLabel_001']
        # Demand ticks have a 10% size gap
        if abs(vellab0.location[1] - vellab1.location[1]) <= (1.1*vellab0.dimensions[1]):
            # Set size and position offsets. Can't just rescale by some factor as we need to shift the position, and also
            # guarantee that they won't still overlap.
            # Instead must set scaling directly. Let the new size be such that the text spans one quarter of the distance to
            # the text tick.
            # For 3D labels :
            newdim = abs(vellab0.location[1] - vellab1.location[1])/4.0
            scalemult = newdim / vellab0.dimensions[1]
            # Shift = original size - new size
            xshift = vellab0.dimensions[0] - (vellab0.dimensions[0]*scalemult)
            yshift = (vellab0.dimensions[1] - (vellab0.dimensions[1]*scalemult))/2.0
                                
            # Now go through the ticks and apply the new sizes and position shifts
            for i in range(len(ticpixpos)):       
                thislab = bpy.data.objects[str(thisregname)+'VelocityLabel_'+str(i).zfill(3)]     
                thislab.scale[0] = thislab.scale[0]*scalemult
                thislab.scale[1] = thislab.scale[1]*scalemult
                thislab.scale[2] = thislab.scale[2]*scalemult
                thislab.location[0] = thislab.location[0] + xshift
                thislab.location[1] = thislab.location[1] + yshift  
                
        
        # Same procedure for the 2D labels
        if CP.viewmode == '2D':
            # Check if the first and second 2D labels overlap in their Y-axis
            vellab0 = bpy.data.objects[str(thisregname)+'VelocityLabel_000_dup']
            vellab1 = bpy.data.objects[str(thisregname)+'VelocityLabel_001_dup']
            # Demand ticks have a 10% size gap. Use x-size this time, due to rotation
            if abs(vellab0.location[1] - vellab1.location[1]) <= (1.1*vellab0.dimensions[0]):
                newdim = abs(vellab0.location[1] - vellab1.location[1])/4.0
                scalemult = newdim / vellab0.dimensions[0]
                # Shift = original size - new size
                xshift = (vellab0.dimensions[0] - (vellab0.dimensions[0]*scalemult))/2.0
                zshift = (vellab0.dimensions[1] - (vellab0.dimensions[1]*scalemult))
                                    
                # Now go through the ticks and apply the new sizes and position shifts
                for i in range(len(ticpixpos)):       
                    thislab = bpy.data.objects[str(thisregname)+'VelocityLabel_'+str(i).zfill(3)+'_dup']     
                    thislab.scale[0] = thislab.scale[0]*scalemult 
                    thislab.scale[1] = thislab.scale[1]*scalemult 
                    thislab.scale[2] = thislab.scale[2]*scalemult
                    thislab.location[1] = thislab.location[1] + xshift
                    thislab.location[2] = thislab.location[2] + zshift  
       
       
    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')
    
    # Make all unselectable
    for ob in bpy.data.objects:
        if (thisregname in ob.name) and (coord in ob.name) and ('Label' in ob.name):
            ob.hide_select = True   


# Set the origin positions of the RA, Dec and Velocity ticks which exist, as well as the scale parameter for the GUI
def setorigins():   
    # Get the current cursor position so we can reset it later   
    oldcpos = bpy.context.scene.cursor_location
    
    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')
    
    # Set the scaling parameter we'll use in the GUI, if found
    labelscal = None
    # Scale for all labels in all axes is the same, so try and get values for scale[0] for all the axes objects and use the 
    # last one found 

    # Each label has certain idiosyncrasies in position which must be accounted for individually. Note that rotation means we
    # sometimes mix the axes for position and size, which is confusing but correct !
    prefix = [regname+'RALabel', regname+'DecLabel', regname+'VelocityLabel'] 
    for labelname in prefix:      
        for ob in bpy.data.objects:
            if labelname in ob.name:
                ob.hide_select = False
                ob.select = True
                # RA ticks - origin should be at upper centre
                if 'RALabel' in labelname:
                    labelscal = ob.scale[0]
                    if '_dup' not in ob.name:
                        obxc = ob.location[0] + (ob.dimensions[0]/2.0)
                        obyc = ob.location[1]
                        obzc = ob.location[2] + ob.dimensions[1]
                    if '_dup' in ob.name:
                        obxc = ob.location[0] + (ob.dimensions[0]/2.0)
                        obyc = ob.location[1] + ob.dimensions[1]
                        obzc = ob.location[2]
                                                                        
                # Dec ticks - origin should be at right centre
                if 'DecLabel' in labelname:
                    labelscal = ob.scale[0]
                    if '_dup' not in ob.name:
                        obxc = ob.location[0] + ob.dimensions[0]
                        obyc = ob.location[1]
                        obzc = ob.location[2] + (ob.dimensions[1]/2.0)
                    if '_dup' in ob.name:
                        obxc = ob.location[0]
                        obyc = ob.location[1] + ob.dimensions[0]
                        obzc = ob.location[2] + (ob.dimensions[1]/2.0)                         
                    
                # Velocity ticks - origin should be at right centre
                if 'VelocityLabel' in labelname:
                    labelscal = ob.scale[0]
                    if '_dup' not in ob.name:
                        obxc = ob.location[0] + ob.dimensions[0]
                        obyc = ob.location[1] + (ob.dimensions[1]/2.0)
                        obzc = ob.location[2]
                    if '_dup' in ob.name:
                        obxc = ob.location[0]
                        obyc = ob.location[1] + (ob.dimensions[0]/2.0)
                        obzc = ob.location[2] + ob.dimensions[1]                                        
                                   
                # Reposition the 3D cursor
                bpy.context.scene.cursor_location = Vector((obxc, obyc, obzc))
            
                # Set the object origin to the cursor position
                bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
                
                bpy.context.scene.update()
                               
                ob.select = False
                ob.hide_select = True
                
    
    # Set the GUI scaling value
    AP.axscale = labelscal
            
    # Restore the 3D cursor position        
    bpy.context.scene.cursor_location = oldcpos
    
                     
                
# MAIN TICK CREATION CODE
# Get the limits of the world coordinates. Velocity is corrected for unit scaling.
minlon, maxlon, minlat, maxlat, minv, maxv = limits()

# Convert RA to time - should only do this if using equatorial coordinates !
# We need to do this to calculate the range of the cube in order to find the tick positions in correct world coordinates. 
# We'll convert back when we come to calculate the pixel positions, since that's what astropy operates in.
minlon = minlon/15.0
maxlon = maxlon/15.0

# Set the coordinate range for each axis. RA might span the midnight discontinuity, which requires a special calculation
if maxlon > minlon:
    rarange  = maxlon-minlon
if maxlon < minlon:
    rarange = maxlon + (24.0-minlon)
# There will never be any discontinuities in velocity or declination
decrange = maxlat-minlat 
velrange = maxv-minv


# If any of the coordinate axes are buggered, they should report nans
if ('nan' in str(rarange)) or ('nan' in str(decrange)):
    print('Aaargh ! There\'s something horrible wrong with the sky coordinates.')
    print('Aborting script and reverting to pixel values for safety. Please consider')
    print('reporting this error so it can be fixed properly.') 
    CP.good_wcs = False

if ('nan' in str(velrange)):
    print('Aaargh, there\'s a horrible problem with the velocity axis.')
    print('Aborting script and reverting to pixel values for safety. Please consider')
    print('reporting this error so it can be fixed properly.')
    CP.good_wcs = False


# The tick-labelling code is designed for sexigesmimal coordinates, so it has problems if the range is < 10 (which would
# normally require labels at sub-integer position, i.e. minutes and seconds). In the future this can be modified for the 
# velocity axis but for now just abort if things don't work.
if velcon == 'radio' or velcon =='optical' or velcon == 'freq': 
    if velrange < 11.0:
        print('Velocity range is too small. Reverting to pixels.')
        print('Higher resolution support will be implemented in a future version of FRELLED.')
        print('If using GHz, you can try MHz instead.')
        CP.good_wcs = False

# Calculate the minimum and minor tick intervals for each axis. Also sets the WCS check to be false if the range is too
# extreme
ramajstep,  raminstep  = setticks(rarange)
decmajstep ,decminstep = setticks(decrange)
velmajstep, velminstep = setticks(velrange)

# One last check : the cube must be in either equatorial or galactic coordinates
guicoordsys = str(AP.coordsys).lower()       # Coordinate system to use for the GIUI
datacordsys = str(getcoordsystype()).lower() # Coordinate system in the original data

# The WriteHeader script ensures the data coordinate system written in the file will be only 'EQUATORIAL', 'GALACTIC', or
# 'UNKNOWN'
# If unknown, set the parameter so we don't proceed any further. This will cause the script calling this one to revert to
# using pixel coordinates
if datacordsys == 'UNKNOWN':
    CP.good_wcs = False
# If the coordinate type is acceptable, set the GUI value to be the same as for the data. This will help the user understand
# which coordinate system the axes are using
else:
    AP.coordsys = datacordsys
    

# By now we've done a myriad on checks as to whether we can use the WCS or not. Only proceed to actually create the WCS axes
# if everything's okay
if CP.good_wcs == True:

    # Set the position of the first ticks for each axis. This is done by rounding the actual minmum value to the nearest 
    # minor tick interval.
    mindec = decminstep * math.ceil(float(minlat)/decminstep)
    minra  = raminstep * math.ceil(float(minlon)/raminstep)
    minvel = velminstep * math.ceil(float(minv)/velminstep)

    # Create lists of the WCS positions for the minor and major ticks for each axis. Note we only do these for the major side 
    # of the axes where the labels will be shown. We assume the same ticks will be present for the mirror side, which should
    # be reasonable except for the very largest cubes. Since pixticklist anyway checks that the ticks are within the pixel 
    # coordinate range of the data, we should never have any ticks outside the cube.
    # RA positions have been calculated using correct (equatorial time) values. We now need to convert these back into 
    # decimal degrees as that's what astropy uses.
    # If the RA doesn't span the midnight discontinuity then things are simple :
    if maxlon > minra:
        raminticks, ramajticks = wcsticklist(minra*15.0, maxlon*15.0, raminstep*15.0, ramajstep*15.0)
    
    # If the RA DOES span the midnight discontinity, then we need to do something a bit more complicated. Run the code twice, first 
    # from 0 to the maximum value :
    if maxlon < minra:
        firstraminticks, firstramajticks = wcsticklist(0.0, maxlon*15.0, raminstep*15.0, ramajstep*15.0)
    # Secondly from the minimum value up to 24.0 - 0.1 arcsec (better than best resolution possible for axes plotting and 
    # avoids having a clash with midnight) :
        secondraminticks, secondramajticks = wcsticklist(minra*15.0, (24.0 - 0.1*(1.0/3600.0))*15.0, raminstep*15.0, ramajstep*15.0)
    # Now we can combine these lists. Since there's only one 0 entry we don't have to remove anything. Subsequent operations 
    # don't depend on order, just the WCS values
        raminticks = secondraminticks + firstraminticks
        ramajticks = secondramajticks + firstramajticks
    
    # Neither declination nor velocity will ever have a discontinuity so their calculation is straightforward
    decminticks, decmajticks = wcsticklist(mindec, maxlat, decminstep, decmajstep)
    velminticks, velmajticks = wcsticklist(minvel, maxv, velminstep, velmajstep)

    # Create lists of the pixel positions of the minor and major ticks for each axis
    # Syntax : pixticklist(maxpix,xpixstep,ypixstep,poslist,coord,mainormirror):
    # Dec pixels, min and maj, main axes
    stepincrement = 1.0    # Initial pixel step when trying to find the tick location of the specified WCS
    decmintickspixmain = pixticklist(sizey+yoffset,0.0,stepincrement,decminticks,'Dec','main')
    decmajtickspixmain = pixticklist(sizey+yoffset,0.0,stepincrement,decmajticks,'Dec','main')
    # Dec pixels, min and maj, mirror axes
    decmintickspixmirr = pixticklist(sizey+yoffset,0.0,stepincrement,decminticks,'Dec','mirror')
    decmajtickspixmirr = pixticklist(sizey+yoffset,0.0,stepincrement,decmajticks,'Dec','mirror')   

    # RA pixels, min and maj, main axes
    ramintickspixmain = pixticklist(sizex+xoffset,stepincrement,0.0,raminticks,'RA','main')
    ramajtickspixmain = pixticklist(sizex+xoffset,stepincrement,0.0,ramajticks,'RA','main')
    # RA pixels, min and maj, mirror axes
    ramintickspixmirr = pixticklist(sizex+xoffset,stepincrement,0.0,raminticks,'RA','mirror')
    ramajtickspixmirr = pixticklist(sizex+xoffset,stepincrement,0.0,ramajticks,'RA','mirror')    
    
    # Have to provide pixstep values for velocity even though not used. Have to give it the "main" keyword but this makes no 
    # difference for velocity labels which is used.
    velmintickspix = pixticklist(sizez+zoffset,0.0,0.0,velminticks,'velocity','main')
    velmajtickspix = pixticklist(sizez+zoffset,0.0,0.0,velmajticks,'velocity','main')

    # Major tick size. Set this as a fixed fraction of the largest axes size.
    # If cube stretching is not set, then the velocity axes might be very different to the others, potentially giving ugly 
    # results. So always proceed here as though stretching were enabled.
    mjtksz = max(sizex,sizey,sizez*(sizex/sizez))
    mjtksz = mjtksz*0.02    # 2% of maximum axis length seems to give nice results

    # Minor tick size
    mntksiz = mjtksz*0.5

    # Draw minor and major declination ticks, left hand side
    drawticks(decmintickspixmain, 'Dec', 'DecMinorTicks', mntksiz)
    drawticks(decmajtickspixmain, 'Dec', 'DecMajorTicks', mjtksz)
    
    # And their counterparts on the right hand side
    drawmirrorticks(decmintickspixmirr, 'Dec', 'DecMinorTicks', mntksiz)
    drawmirrorticks(decmajtickspixmirr, 'Dec', 'DecMajorTicks', mjtksz)   

    # Draw minor and major right ascension ticks, bottom
    drawticks(ramintickspixmain, 'RA', 'RAMinorTicks', mntksiz)
    drawticks(ramajtickspixmain, 'RA', 'RAMajorTicks', mjtksz)
    
    # Draw minor and major right ascension ticks, top
    drawmirrorticks(ramintickspixmirr, 'RA', 'RAMinorTicks', mntksiz)
    drawmirrorticks(ramajtickspixmirr, 'RA', 'RAMajorTicks', mjtksz)    

    # Draw minor and major z-axis ticks (unlike spatial coordinates, these can be done in a single routine as the velocity is
    # indpendent of spatial position)
    drawvelticks(velmintickspix, 'VelMinorTicks', mntksiz)
    drawvelticks(velmajtickspix, 'VelMajorTicks', mjtksz)


    # Might need to have a third type. E.g. if doing half-degree steps, may want the whole degrees to be larger.

    # Add the text labels. Syntax : list of pixel positions, list of corresponding wcs values, coordinate type, major tick 
    # size, name of input region
    addlabels(ramajtickspixmain,ramajticks,'RA',mjtksz,regname)
    addlabels(decmajtickspixmain,decmajticks,'Dec',mjtksz,regname)
    addlabels(velmajtickspix,velmajticks,'Velocity',mjtksz,regname)

     
    # Set the text origin to be centred on the associated ticks. This means that when rescaling everything will still look 
    # nice unless the user foolishly chooses extreme values.
    setorigins()
    
    # Set the font scaling GUI parameter - the update function is disabled so this won't cause any recursion
    # Try to get any labels that might have been created, at least one should definitely exist. All sizes should be the same 
    # so we can just take the first one that exists
    obforscale = None
    if obforscale is None:
        obforscale =  bpy.data.objects.get(str(regname)+'RALabel_000')
    if obforscale is None:
        obforscale =  bpy.data.objects.get(str(regname)+'DecLabel_000')
    if obforscale is None:
        obforscale =  bpy.data.objects.get(str(regname)+'VelocityLabel_000')           
    
    AP.fscale = obforscale.scale[0]

    
# Close the FITS file to free up memory
fitsfile.close()


# Set the layer list for the objects
oblayers = [False]*20
oblayers[axisoblay] = True

# List of the objects so we can set their layers when we're on the correct scene
oblist = []

# For all objects on the current (FITS Data) scene, add them to the list, unlink them from here and link them to the desired 
# final scene
for ob in bpy.context.scene.objects:
    oblist.append(ob)
    scn.objects.unlink(ob)
    final_scene.objects.link(ob)
        
# Change back to the original scene
bpy.context.screen.scene = final_scene

# Set the object layers
for ob in oblist:
    ob.layers = oblayers
    
# Re-enable the font scaling update function
CP.doupdatescales = True

# And for the whole cube
AP.dorescale = True
    
# Re-enable the modal views script
CP.use_modal_views = True