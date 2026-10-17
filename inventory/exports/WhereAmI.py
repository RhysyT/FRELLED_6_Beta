# Get the world coordinates from the current pixel postion

# Script executed by : ExportRegionButton.py; FRELLEDAnalysis.py; LoadDataButton.py; MakeMap_Renzo.py; MakeMap_SDSS.py;
# MakeMap_Velocity.py; MiriadQuickButton.py; QueryNEDButton.py; QuerySDSSButton.py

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

# Internal module imported as a function
import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import GetWCSCoordType
imp.reload(GetWCSCoordType)
from GetWCSCoordType import getcoordsystype

import PopUpError
imp.reload(PopUpError)
from PopUpError import popup


# Suppress annoying warnings about invalid keywords in the FITS header, parsing data values, and Stokes cubes
warnings.filterwarnings("ignore", message="Invalid 'BLANK' keyword in header.")
warnings.filterwarnings("ignore", message="Could not parse unit Data Value")
warnings.filterwarnings("ignore", message="Cube is a Stokes cube")

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# This script should only be called after WriteHeader, which sets the good_wcs parameter to determine if the file has a good 
# WCS or not.
# But as an extra check, run the CheckFITSHeader.py script as well
exec(bpy.data.texts['CheckFITSHeader.py'].as_string())


# Only proceed with this script if the WCS is available
if CP.good_wcs == True:
    
    # Get the stretch factor of the displayed data
    stretchfac = 1.0
    cubestretch = CP.do_stretch
    if cubestretch == True:
        stretchfac = getstretch('onlystretch')
       
    # Get the name of the FITS file from the GUI - we use the file specified from the Analysis tab (automatically set when
    # loaded via the Display tab) just in case there's a difference between the two
    fitsfilename = AP.analysis_fullfilename

    # Get the dimensions of the data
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
    stretchfac = 1.0
    cubestretch = CP.do_stretch
    if cubestretch == True:
        stretchfac = sizex/sizez
        
        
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

    # Most of the time the user will specify the velocity explicitly (as above). However there are two significant exceptions:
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
            wx1, wy1, wz1 = scube.wcs.wcs_pix2world(0,0,zoffset/stretchfac,0)
            wx2, wy2, wz2 = scube.wcs.wcs_pix2world(0,0,(zoffset+sizez)/stretchfac,0)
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
        # If velcon is still set to native, we need to force it, so go with FELO
        if velcon == 'native':
            velcon = 'optical'  
        vcube = scube.with_spectral_unit(units.km / units.s, velocity_convention=velcon, rest_value=rfq_value * units.Hz) 
        vunit = 1000.0

    # Now we get the 3D cursor postion    
    for thing in bpy.context.window.screen.areas:
        if thing.type == 'VIEW_3D':
            space = thing 
    cpos = space.spaces[0].cursor_location

    cx = cpos[0]
    cy = cpos[2]
    cz = cpos[1]

    cpass = True
    # Originally this was intended to prevent the script operating if the cursor was outside the cube boundaries, however this
    # was found to be over-zealous. The parameter is retained to avoid having to un-indent a load of code below, which does
    # error trapping for the (more liberal and more accurate) case that world coordinates are incalculable for whatever reason


    # Convert decimal to sexigesimal coordinates. Negative declinations should be input as absolute values and converted back
    # to negative afterwards.
    def sexconv(deg):
        global datetime, modf
        # Convert using datetime module to sexigesmial format. Only use the fractional part, since the module is designed for 
        # time and will return values in days if the "hours" are over 24.
        dfdeg = str(datetime.timedelta(hours=modf(deg)[0]))
        
        # All we need to do is replace the first part of the value with the integer from the orignal. Since we gave a 
        # fractional value above, the format will always be identical (0:XX:XX). This means we can split the string by 
        # character position.
        fdeg = str(int(modf(deg)[1]))+':'+dfdeg[2:]
        
        return fdeg

    if cpass == True:
        cubewcs = vcube.wcs
        wx, wy, wz = cubewcs.all_pix2world(cx,cy,cz/stretchfac,0)
        
        # Need some small conversions
        # wz is always in m/s, have to convert
        wz = wz/vunit
        
        # Round RA, Dec to 6 dp to prevent small rounding-down errors, e.g. 1:30:00 -> 1:29:59.9. Not necessary for velocity 
        # as no integer shifts possibe
        wx = round(float(wx),6)
        wy = round(float(wy),6)
        
        # Check both values for NaN. If either are, warn the user and do not proceed.
        if math.isnan(wx) == True or math.isnan(wy) == True:
            print('Coordinate calaculation invalid at this point ! Leaving current values unaltered.')            
            popup('Sorry, cannot calculate WCS at this position !', "Coordinate error !")
                
            
        if math.isnan(wx) == False and math.isnan(wy) == False:
            # We currently have the world coordinates in their native decimal values. We should now convert from the native
            # to GUI coordinate system and set the decimal coordinate boxes. These boxes themselves call update functions to
            # set the sexigesimal boxes, so this does not need to be done here as well.
            
            # Get the coordinates of the data and the GUI setting. Convert both to lowercase so we can compare them correctly.
            guicoordsys = str(AP.coordsys).lower()       # Coordinate system to use for the GIUI
            datacordsys = str(getcoordsystype()).lower() # Coordinate system in the original data
            
            # Only need to do a conversion if the coordinate systems of the GUI and the data are different. Also we only need
            # to update the decimal boxes, as these have their own update functions to set the sexigesimal values.
            if guicoordsys != datacordsys:
                # 1) Convert from equatorial to galactic
                if datacordsys == 'equatorial':
                    equatorial_coord = SkyCoord(ra=wx*u.degree, dec=wy*u.degree, frame='icrs')
                    galactic_coord = equatorial_coord.galactic
                
                    # Set the new value in the boxes
                    AP.ralon = galactic_coord.l.value
                    AP.dclat = galactic_coord.b.value
                
                # 2) Convert from galactic to equatorial
                if datacordsys == 'galactic':
                    galactic_coord = SkyCoord(l=wx*u.degree, b=wy*u.degree, frame='galactic')
                    equatorial_coord = galactic_coord.icrs
                
                    # Set the new value in the boxes
                    AP.ralon = equatorial_coord.ra.value
                    AP.dclat = equatorial_coord.dec.value
            
            # Otherwise, if the two coordinate systems are the same, we can set the boxes with no further adjustments
            else:    
                AP.ralon = wx
                AP.dclat = wy
                               
            # Convert to sexigesimal for printing the output to the terminal
            # Have to convert to units of time for equatorial coordinates, but not for galactic
            if guicoordsys == 'equatorial':
                ra = sexconv(AP.ralon/15.0)
            if guicoordsys == 'galactic':
                ra = sexconv(AP.ralon)
                
            # Declination is always in units of degrees of arc, but can be negative. Easiest solution is to operate on the 
            # positive version and convert back to negative later
            dc = sexconv(abs(AP.dclat))
            # Add negative sign to string if necessary (dc is only used for printing to the console, nothing else)
            if AP.dclat < 0.0:
                dc = '-'+dc
            
            AP.wcvel = float(wz)
                         
            
            # Print the coordinates in both sexigesimal and decimal format to the terminal, as long as this is enabled
            # (disabled when using miriad)
            if AP.wcsprint == True:
                print('Current location (sexigesimal) :')
                print(ra, dc, wz)
                print('Current location (decimal degrees) :')
                print(round(AP.ralon,8), round(AP.dclat,8), wz)
                print('')
            
            # For calculating the world coordinates, the exact value of the cursor position (float variable) is used. However 
            # for GUI display we need to use an integer
            AP.xx = int(round(cx))
            AP.yy = int(round(cy))
            AP.zz = int(round(cz/stretchfac))
            
            # Updating the GUI calls an update function, but in this case we don't want that. The menu is limited to integer 
            # values, but the exact values may not necessarily be integers. So reset the true cursor position to its original
            # values.
            
            space.spaces[0].cursor_location[0] = cx
            space.spaces[0].cursor_location[2] = cy
            space.spaces[0].cursor_location[1] = cz

    # Close the FITS file
    fitsfile.close()
    # Should we also close scube ?
    
    
# If the WCS is not available, just update the GUI pixel position (the screen doesn't get updated correctly otherwise)
if CP.good_wcs == False:
    
    # Check the primary FITS file exists, if not, warn the user (unless the message needs to be suppressed; this is only the
    # case in the Developer script for resetting all properties)
    if os.path.isfile(CP.fullfilename) == False and bpy.data.scenes['Blender Data'].develop_props.nowarn == False:
        print('FITS file',CP.fullfilename,'not found ! Please choose a valid FITS file using the file brower in the uppermost panel.')
        popup('FITS file not found !', "File not found !")
    elif os.path.isfile(CP.fullfilename) == True:     
        # Get the stretch factor
        stretchfac = getstretch('onlystretch')
        
        # Get the 3D cursor postion    
        for thing in bpy.context.window.screen.areas:
            if thing.type == 'VIEW_3D':
                space = thing 
        cpos = space.spaces[0].cursor_location
        
        cx = cpos[0]
        cy = cpos[2]
        cz = cpos[1]
        
        AP.xx = int(round(cx))
        AP.yy = int(round(cy))
        AP.zz = int(round(cz/stretchfac))
        
    # Note that getstretch is called earlier, but only after CheckFITSHeader, which includes a similar check to ensure the
    # file exists.
    
       
    