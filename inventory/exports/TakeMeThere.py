# Set the pixel position from the world coordinates
# NOTE : Interestingly, scripts called externally do not always) set their variables as local. Hence here we have "localvel" 
# and "localstretchfac" to ensure no conflicts with other scripts

# Script executed by : FRELLEDAnalysis.py; ImportRegions.py

import bpy
from astropy.io import fits as pyfits
from astropy.wcs import WCS
from astropy import units
import datetime
import os
from math import modf
import spectral_cube
from spectral_cube import SpectralCube
import warnings
import imp

# Internal scripts imported as functions
import AutoFindProjection
imp.reload(AutoFindProjection)
from AutoFindProjection import getprojection

import DecimalCoords
imp.reload(DecimalCoords)
from DecimalCoords import decmconvert

import GetWCSCoordType
imp.reload(GetWCSCoordType)
from GetWCSCoordType import getcoordsystype

# Suppress annoying warnings about invalid keywords in the FITS header and Stokes cubes
warnings.filterwarnings("ignore", message="Invalid 'BLANK' keyword in header.")
warnings.filterwarnings("ignore", message="Cube is a Stokes cube")

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

# Check if the file has a good WCS or not (FITS header should already exist by this point)
exec(bpy.data.texts['CheckFITSHeader.py'].as_string())

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props


# Only proceed if there's a valid WCS (pixel coordinates are handled elsewhere)
if CP.good_wcs == True:
    # Get the name of the FITS file from the GUI
    fitsfilename = AP.analysis_fullfilename

    # Get the dimensions of the file
    fitsfile = pyfits.open(fitsfilename)
    header = fitsfile[0].header

    sizex = float(fitsfile[0].header['NAXIS1'])
    sizey = float(fitsfile[0].header['NAXIS2'])
    sizez = float(fitsfile[0].header['NAXIS3'])
       
    # Correction to velocity units - they must be in lowercase or astropy gets all prissy and starts chucking its toys out of 
    # the pram. Which is extra-silly because it doesn't even use this keyword !
    if 'CUNIT3' in header:
        # This is probably not 100% robust but it's good enough. Convert to lower case if we have units with a division, e.g., 
        # velocities. For frequencies assume the units are suitable anyway, e.g. Hz, MHz etc.
        if '/' in fitsfile[0].header['CUNIT3']:
            fitsfile[0].header['CUNIT3'] = str(fitsfile[0].header['CUNIT3']).lower() 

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
        
        print('')
        print('*** WARNING ! Rest frequency not found in FITS header, using the value specified in the Analysis tab,')
        print('spectral coordinates panel ! ***')  
        print('')        
        
    # Spectral-cube does not properly handle non-linear velocity axes, e.g. where the channel width is constant in frequency 
    # rather than velocity. But it can handle the conversion from frequency (which is linear) to anything else just fine. So 
    # what we have to do is :
    # Read in the cube with the spectral-cube module :
    scube = SpectralCube.read(fitsfile) 
    # Convert the spectral axis to frequency. Unlike other conversions we just need to specify the units for this :
    fcube = scube.with_spectral_unit(units.Hz)
    # Update the header values in the FITS file in memory, using the new values that spectral-cube has created :
    # (By setting "fitsfile[0]" directly, we ensure the changes happen to the file loaded into memory. We don't need to alter 
    # the file itself or save a new copy)
    fitsfile[0].header['CRVAL3'] = fcube.wcs.wcs.crval[2]
    fitsfile[0].header['CDELT3'] = fcube.wcs.wcs.cdelt[2]
    fitsfile[0].header['CTYPE3'] = fcube.wcs.wcs.ctype[2]
    
    if 'CUNIT3' in header:
        fitsfile[0].header['CUNIT3'] = 'Hz'

    # Re-read into spectral-cube with the updated header parameters
    scube = SpectralCube.read(fitsfile) 
    
    # For the velocity axis we need to know if the cube has been stretched, and if so by how much
    localstretchfac = 1.0
    cubestretch = CP.do_stretch
    if cubestretch == True:
        localstretchfac = sizex/sizez
        
        
    # Get the rest frequeny and convert it into hertz
    rfq = AP.restfreq_string
    rfq_value = float(rfq.split(' ')[0])
    rfq_units = rfq.split(' ')[1]
    if rfq_units == 'MHz':
        rfq_value = rfq_value * 1E6
    if rfq_units == 'GHz':
        rfq_value = rfq_value * 1E9


    # Get the velocity convention to use (frequency, radio, optical)    
    vtype = AP.spectral_menu
    if vtype == 'freq':
        velcon = 'optical'  # Has to be set syntactically, but not actually used
    if vtype == 'velo':
        velcon = 'radio'
    if vtype == 'felo':
        velcon = 'optical'
    if vtype == 'relat':
        velcon = 'relativistic'  

    # Most of the time the user will specify the velocity explicitly (as above). However there are two significant exceptions :
    # 1) They don't know the coordinates they want so they just use the cube defaults 
    # 2) They've specified to use pixels, which can be useful for drawing the axes, but there is actually a proper WCS
    # availble - in this case also try to use the cube defaults
    # Update the GUI menu if user asks for default (so they know what it is they're actually getting), but don't do this if
    # they want pixels, as this may be confusing                  
    if vtype == 'default' or vtype == 'pix':
        velcon = 'native'
        menuupdate = True
    if vtype == 'pix':
        velcon = 'native'
        menuupdate = False  
        
    if velcon == 'native': 
        nativeunit = str(scube.spectral_axis.unit)
        # If velocity, set to use optical convention. Everything else can then proceed as below. Not sure how to work out the 
        # true native convention of a file, though the user can manually set it in the Analysis menu anyway.
        if 'm / s' in nativeunit:
            velcon = 'optical'
            if menuupdate == True:
                AP.spectral_menu = 'felo'
        # If frequency, then we need to determine the spectral axis range to see if MHz or GHz would be more sensible
        if 'Hz' in nativeunit:
            if menuupdate == True:
                AP.spectral_menu = 'freq'
            wx1, wy1, wz1 = cubewcs.wcs_pix2world(0,0,zoffset/nstretchfac,0)
            wx2, wy2, wz2 = cubewcs.wcs_pix2world(0,0,(zoffset+sizez)/nstretchfac,0)
            surange = abs(wz1-wz2)
            # Use MHz if range below 10 GHz, or GHz if greater than 10 GHz
            if surange < 10E9:
                rfq_units = 'MHz' # velcon
            if surange >= 10E9:
                rfq_units = 'GHz' # velcon   

 
    # Convert the spectral axis to the requested type
    if vtype == 'freq':
        if rfq_units == 'MHz':
            vcube = scube.with_spectral_unit(units.MHz, velocity_convention='optical', rest_value=rfq_value * units.Hz)
            vunit = 1E6
        if rfq_units == 'GHz':
            vcube = scube.with_spectral_unit(units.GHz, velocity_convention='optical', rest_value=rfq_value * units.Hz)
            vunit = 1E9
    # If not frequency, then always use units of km/s
    if vtype != 'freq':  
        vcube = scube.with_spectral_unit(units.km / units.s, velocity_convention=velcon, rest_value=rfq_value * units.Hz) 
        vunit = 1000.0


    # Now we get the 3D cursor postion    
    for thing in bpy.context.window.screen.areas:
        if thing.type == 'VIEW_3D':
            space = thing 
    cpos = space.spaces[0].cursor_location

    # For reference
    #cx = cpos[0]
    #cy = cpos[2]
    #cz = cpos[1]
    
    # We can get the world coordinates from the GUI boxes, however, we need to ensure the values are in the same system as the
    # original FITS data.
    # First get the coordinates of the data and the GUI setting. Convert both to lowercase so we can compare them correctly.
    guicoordsys = str(AP.coordsys).lower()       # Coordinate system to use for the GIUI
    datacordsys = str(getcoordsystype()).lower() # Coordinate system in the original data
    
    # Only need to do a conversion if the coordinate systems of the GUI and the data are different.
    if guicoordsys != datacordsys:
        # Get world coordinates (whatever units) from the decimal GUI boxes
        wcx = AP.ralon
        wcy = AP.dclat
        
        # 1) Display is galactic, original data is equatorial
        if datacordsys == 'equatorial':
            # Convert the displayed galactic data to equatorial coordinates
            galactic_coord = SkyCoord(l=wcx*u.degree, b=wcy*u.degree, frame='galactic')
            equatorial_coord = galactic_coord.icrs
            
            # Extract the converted values
            wcx_c = equatorial_coord.ra.value
            wcy_c = equatorial_coord.dec.value
                   
        # 2) Display is equatorial, original data is galactic
        if datacordsys == 'galactic':    
            # Convert the displayed equatorial data to galactic coordinates          
            equatorial_coord = SkyCoord(ra=wcx*u.degree, dec=wcy*u.degree, frame='icrs')
            galactic_coord = equatorial_coord.galactic
            
            # Extract the converted values
            wcx_c = galactic_coord.l.value
            wcy_c = galactic_coord.b.value
            
    
    # Otherwise, if the two coordinate systems are the same, we can just use the GUI values
    else:    
        wcx_c = AP.ralon
        wcy_c = AP.dclat    


    # Convert velocity to Hz or m/s
    localvel = float(AP.wcvel) * vunit

    cubewcs = vcube.wcs

    px, py, pz = cubewcs.all_world2pix(wcx_c,wcy_c,localvel,0)

    # The function returns single-value arrays. Use floats for the actual cursor values - there will be numerical errors but
    # only at the nth decimal place
    px = float(px)
    py = float(py)
    pz = float(pz)

    #  We have to display integer values for the GUI. In 2D mode this also triggers the background script to set the frame.
    scn = bpy.context.scene
    # In 3D mode no special changes are necessary
    if scn.name == '3D':
        AP.xx = int(round(float(px)))
        AP.yy = int(round(float(py)))
        AP.zz = int(round(float(pz)))
   
    # In 2D mode, we need to ensure the values are centred if they would otherwise exceed the cube boundaries. Specifically,
    # we here care about the slice (along the line of sight, into the screen), since we need to set the current frame. We
    # don't care about the other axes at all.
    if scn.name == '2D':
        # Find out which projection we're viewing
        projection = getprojection()
       
        # Get the frame limit
        maxframe = bpy.data.scenes['2D'].frame_end
       
        if projection  == 'XY':
            # If the slice would be outside the cube, show the slice at the nearest edge
            if float(pz) < 0.0 or float(pz) > bpy.data.scenes['2D'].frame_end:
                if float(pz) < 0.0:
                    AP.zz = 0
                    print('Warning : requested position outside cube in spectral axis, displaying channel 0...')
                
                if float(pz) > bpy.data.scenes['2D'].frame_end:
                    AP.zz = bpy.data.scenes['2D'].frame_end
                    print('Warning : requested position outside cube in spectral axis, displaying channel number '+str(AP.zz)+'...')
            
            # If the slice would be inside the cube, use that value
            if float(pz) >= 0.0 and float(pz) <= bpy.data.scenes['2D'].frame_end:
                AP.zz = int(round(float(pz)))
 
        if projection  == 'XZ':
            # If the slice would be outside the cube, show the slice at the nearest edge
            if float(py) < 0.0 or float(py) > bpy.data.scenes['2D'].frame_end:
                if float(py) < 0.0:
                    AP.yy = 0
                    print('Warning : requested position outside cube in Y axis, displaying slice 0...')
                    
                if float(py) > bpy.data.scenes['2D'].frame_end:
                    AP.yy = bpy.data.scenes['2D'].frame_end
                    print('Warning : requested position outside cube in Y axis, displaying slice number '+str(AP.yy)+'...')
            
            # If the slice would be inside the cube, use that value
            if float(py) >= 0.0 and float(py) <= bpy.data.scenes['2D'].frame_end:
                AP.yy = int(round(float(py)))
                
        if projection  == 'ZY':
            # If the slice would be outside the cube, show the slice at the nearest edge
            if float(px) < 0.0 or float(px) > bpy.data.scenes['2D'].frame_end:
                if float(px) < 0.0:
                    AP.xx = 0
                    print('Warning : requested position outside cube in X axis, displaying slice 0...')
                   
                if float(px) > bpy.data.scenes['2D'].frame_end:
                    AP.xx = bpy.data.scenes['2D'].frame_end
                    print('Warning : requested position outside cube in X axis, displaying slice number '+str(AP.xx)+'...')   
            
            # If the slice would be inside the cube, use that value
            if float(px) >= 0.0 and float(px) <= bpy.data.scenes['2D'].frame_end:
                AP.xx = int(round(float(px)))  
        

    # Calculated z-pixel can be displayed directly for the GUI menu, but stretching must be included in the cursor calculation
    space.spaces[0].cursor_location[0] = px
    space.spaces[0].cursor_location[2] = py
    space.spaces[0].cursor_location[1] = pz* localstretchfac

    # Close the FITS file
    fitsfile.close()
    # Do we need to close the scube as well ?