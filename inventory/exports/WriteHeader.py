# Script to write the FITS header to a text file. Also sets an internal Blender variable checking whether we can use WCS for 
# the axes or not

# NOTE 1 : While we can use different FITS files for visualisation and analysis, this assumes that they have identical WCS,
# hence we only need to write the WCS for one file. In principle we could write them for both, but the general case of
# matching non-identical WCS is extremely difficult, so let's not do that.

# NOTE 2 : While we name the FITS header according to the name of the file, it's still not advisable to work with multiple
# FITS files in the same directory. It should be fine for pure visualisation but may cause conflicts for any analysis tasks
# which produce output files.

# Script executed by : FRELLEDGUI.py; LoadDataButton.py; RecalculateAxesButton.py

import bpy
import glob
import os
import numpy
import matplotlib
from astropy.io import fits as pyfits
import re

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

# Check if the WCS subdirectory exists, and if not, create it
if os.path.isdir('WCSFiles') == False:
    os.mkdir('WCSFiles')          
subdir = '/WCSFiles/'

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# Open the FITS file and get the header
fitsfile = pyfits.open(CP.fullfilename)
header = fitsfile[0].header


# Name the text file we'll produce according to the FITS file specified in the GUI menu. Use a regular expression to split the
# file name by the '.fit' extension; all files must contain at least this. The regular expression allows us to be case
# insensitive. Valid extensions are .fit, .fits, .FIT and .FITS. 
# This is not 100% robust as the filename might contain ".fit" somewhere else other than as an extension, but this will have
# to do.
fitsbasename = re.split('.fit', CP.fits_file, flags=re.IGNORECASE)[0]
fitsheaderfilename = CP.fits_file.split('.')[0]+'FitsHeader.txt'
file = open(fitsheaderfilename,'w')


# May have 4 axes. If so, we can only deal with this if the 4th axis is 4th in the sequence
if header['NAXIS'] == 4:
    print('Warning ! Only partial support for 4-axis cubes, this may not work !')
    image = fitsfile[0].data
    if image.shape[0] == 1:
        print('Nope, this isn\'t going to work. Please use the FixAxes.py script in the ExtraScripts directory to reshape the cube.')
        CP.good_wcs = False
        

# May not always have a WCS, or the right kind of WCS. If not, set fake values.
try:
    if 'DEC' in str(header['CTYPE2']) and 'RA' in str(header['CTYPE1']):
        file.write('TYPE=EQUATORIAL'+'\n')
    if 'GLAT' in str(header['CTYPE2']) and 'GLON' in str(header['CTYPE1']):
        file.write('TYPE=GALACTIC'+'\n')
        
    # If cube has the axes types set but to something other than galactic or equatorial, assume the cube has simulation data.
    if ('DEC' not in str(header['CTYPE2'])) or ('RA' not in str(header['CTYPE1'])):
        if ('GLAT' not in str(header['CTYPE2'])) or ('GLON' not in str(header['CTYPE1'])):
            file.write('TYPE=UNKNOWN'+'\n') 
            CP.good_wcs = False
            CP.whoops = 'Unknown celestial coordinate type !'
        
# Any other problems (i.e. fatal errors) will also assume the cube is simulated data.
except:
    file.write('TYPE=UNKNOWN'+'\n')
    CP.good_wcs = False
    CP.whoops = 'Unknown celestial coordinate type !'

try:
    if 'SIN' in str(header['CTYPE2']) and 'SIN' in str(header['CTYPE1']):
        file.write('WCS=SIN'+'\n')
    elif 'CAR' in str(header['CTYPE2']) and 'CAR' in str(header['CTYPE1']):
        file.write('WCS=CAR'+'\n')
    elif 'NCP' in str(header['CTYPE2']) and 'NCP' in str(header['CTYPE1']):
        file.write('WCS=NCP'+'\n')
    elif 'TAN' in str(header['CTYPE2']) and 'TAN' in str(header['CTYPE1']):
        file.write('WCS=TAN'+'\n')      
    else:
        file.write('WCS=UNKNOWN'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown celestial coordinate type !'
except:
    file.write('WCS=UNKNOWN'+'\n')
    CP.good_wcs = False
    CP.whoops = 'Unknown celestial coordinate type !'

try:
    if 'DEC' in str(header['CTYPE2']) or 'GLAT' in str(header['CTYPE2']):
        file.write('CRVAL2='+str(header['CRVAL2'])+'\n')
    else:
        file.write('CRVAL2=9999.0'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown celestial coordinate type !'
except:
    file.write('CRVAL2=9999.0'+'\n')
    CP.good_wcs = False
    CP.whoops = 'Unknown celestial coordinate type !'

try:
    if 'DEC' in str(header['CTYPE2']) or 'GLAT' in str(header['CTYPE2']):
        file.write('CRPIX2='+str(header['CRPIX2'])+'\n')
    else:
        file.write('CRPIX2=9999.0'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown celestial coordinate type !'
except:
    file.write('CRPIX2=9999.0'+'\n')
    CP.good_wcs = False
    CP.whoops = 'Unknown celestial coordinate type !'

try:
    if 'DEC' in str(header['CTYPE2']) or 'GLAT' in str(header['CTYPE2']):
        file.write('CDELT2='+str(header['CDELT2'])+'\n')
    else:
        file.write('CDELT2=9999.0'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown celestial coordinate type !'
except:
    try:
        file.write('CDELT2='+str(header['CD2_2'])+'\n')
    except:
        file.write('CDELT2=9999.0'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown celestial coordinate type !'

try:
    if 'RA' in str(header['CTYPE1']) or 'GLON' in str(header['CTYPE1']):
        file.write('CRVAL1='+str(header['CRVAL1'])+'\n')
    else:
        file.write('CRVAL1=9999.0'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown celestial coordinate type !'
except:
    file.write('CRVAL1=9999.0'+'\n')
    CP.good_wcs = False
    CP.whoops = 'Unknown celestial coordinate type !'

try:
    if 'RA' in str(header['CTYPE1']) or 'GLON' in str(header['CTYPE1']):
        file.write('CRPIX1='+str(header['CRPIX1'])+'\n')
    else:
        file.write('CRPIX1=9999'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown celestial coordinate type !'
except:
    file.write('CRPIX1=9999.0'+'\n')
    CP.good_wcs = False
    CP.whoops = 'Unknown celestial coordinate type !'

try:
    if 'RA' in str(header['CTYPE1']) or 'GLON' in str(header['CTYPE1']):
        file.write('CDELT1='+str(header['CDELT1'])+'\n')
    else:
        file.write('CDELT1=9999.0'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown celestial coordinate type !'
except:
    try:
        file.write('CDELT1='+str(header['CD1_1'])+'\n')
    except:
        file.write('CDELT1=9999.0'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown celestial coordinate type !'


# May have channel values in km/s or m/s. If not specified, assume m/s. If in km/s, multiply values by 1000 (easiest way to
# convert for compatibility with other scripts.
cmult = 1.0

try:
    cunit = str(header['CUNIT3'])
    if 'KM/S' in cunit:
        cmult = 1000.0
    else:
        cmult = 1.0
except:
    cmult = 1.0

try:
    file.write('CRVAL3='+str(header['CRVAL3']*cmult)+'\n')
except:
    file.write('CRVAL3=9999.0'+'\n')
    CP.good_wcs = False
    CP.whoops = 'Unknown spectral coordinate type !'

# Pixel values are pixel values, and aren't related to velocity
try:
    file.write('CRPIX3='+str(header['CRPIX3'])+'\n')
except:
    file.write('CRPIX3=9999'+'\n')
    CP.good_wcs = False
    CP.whoops = 'Unknown spectral coordinate type !'

try:
    file.write('CDELT3='+str(header['CDELT3']*cmult)+'\n')
except:
    try:
        file.write('CDELT3='+str(header['CD3_3'])+'\n')
    except:
        file.write('CDELT3=9999.0'+'\n')
        CP.good_wcs = False
        CP.whoops = 'Unknown spectral coordinate type !'

# Spectral axis type. Also set the Bender internal property
try:
    file.write('CTYPE3='+str(header['CTYPE3'])+'\n')
    # If the user has requested Default, need to check what's in the header and set the available options : felo, velo, freq
    if AP.spectral_menu == 'default':
        if 'felo' in str(header['CTYPE3']) or 'FELO' in str(header['CTYPE3']):
            AP.spectral_menu = 'felo'
        if 'velo' in str(header['CTYPE3']) or 'VELO' in str(header['CTYPE3']):
            AP.spectral_menu = 'velo'   
        if 'freq' in str(header['CTYPE3']) or 'FREQ' in str(header['CTYPE3']):
            AP.spectral_menu = 'freq' 
# If we can't find the value, assume optical velocity convention
except:
    file.write('CTYPE3=FELO'+'\n')
    AP.spectral_menu = 'felo'
# This isn't terribly important, since the astropy modules are able to convert between many different conventions. More
# important is to have the rest frequency. We don't need to set a bad WCS here since not every file specifies the axis
# convention, since software can alter this - it's not really a function of the data


# These keywords should ALWAYS be present
file.write('NAXIS='+str(header['NAXIS'])+'\n')
file.write('NAXIS1='+str(header['NAXIS1'])+'\n')
file.write('NAXIS2='+str(header['NAXIS2'])+'\n')

# Since we're going to allow 2D files, the naxis3 keyword may not always be present
try:
    file.write('NAXIS3='+str(header['NAXIS3'])+'\n')
except:
    # If we're in 3D mode and the file is 2D, send an error message
    if CP.viewmode == '3D':
        CP.whoops = 'ERROR : 2D files cannot be shown in 3D mode. Use the 2D viewing mode instead.'


# Write the rest frequency, if present. Also set the Blender internal spectral properties. SInce the FITS header frequency
# will be in Hz, convert to MHz (still gives sensible values in GHz).
if 'RESTFREQ' in header:
    file.write('RESTFREQ='+str(header['RESTFREQ'])+'\n')
    AP.restfreq_string = str(float(header['RESTFREQ'])/1E6)+' MHz'
elif 'RESTFRQ' in header:
    file.write('RESTFREQ='+str(header['RESTFRQ'])+'\n')
    AP.restfreq_string = str(float(header['RESTFRQ'])/1E6)+' MHz'
elif 'FREQ0' in header:
    file.write('RESTFREQ='+str(header['FREQ0'])+'\n')
    AP.restfreq_string = str(float(header['FREQ0'])/1E6)+' MHz'
else:
    # If the rest frequency is not found in the header, use the GUI value. Warn the user, but do not cause an error.
    rfq = AP.restfreq_string
    rfq_value = float(rfq.split(' ')[0])
    rfq_units = rfq.split(' ')[1]
    
    if rfq_units == 'MHz':
        rfq_value = rfq_value * 1E6
    if rfq_units == 'GHz':
        rfq_value = rfq_value * 1E9
        
    file.write('RESTFREQ='+str(rfq_value)+'\n')
    
    print('')
    print('*** WARNING ! Rest frequency not found in FITS header, using the value specified in the Analysis tab,')
    print('spectral coordinates panel ! ***')  
    print('')  
    
    
try:
    file.write('BMAJ='+str(header['BMAJ'])+'\n')
except:
    file.write('BMAJ=0.0'+'\n')

try:
    file.write('BMIN='+str(header['BMIN'])+'\n')
except:
    file.write('BMIN=0.0'+'\n')
    
try:
    file.write('BPA='+str(header['BPA'])+'\n')
except:
    file.write('BPA=0.0'+'\n')
        

file.close()

# Also close the FITS file
fitsfile.close()