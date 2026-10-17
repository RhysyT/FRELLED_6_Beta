# Script to reshape 4-axis data cubes to 3, because 4 axes make no sense. Runs externally to Blender.
# To use, place the script in the same directory as the FITS file. Provide the filename using the variable marked below.
# Run the script. The original file will be unaltered and a new file produced of the name "_3Axes.fits".

import glob
import os
import numpy
from astropy.io import fits as pyfits
import shutil

# Change to directory where script is located
abspath = os.path.abspath(__file__)
dname = os.path.dirname(abspath)
os.chdir(dname)

# *** ONLY PARAMETER THE USER NEEDS TO SET IS THE FILE NAME ***
fitsfilename = 'NGC628.fits'
# *** NO NEED TO DO ANYTHING ELSE ! ***

fitsprefix = fitsfilename.split('.fits')[0]

fitsfile = pyfits.open(fitsfilename)
image  = fitsfile[0].data
header = fitsfile[0].header

naxes = fitsfile[0].header['NAXIS']

if (naxes <= 3):
    print('Your image has 3 or fewer dimensions. You do not need this program.')
    exit()
if (naxes > 4):
    print('Your image has more than 4 dimensions. That is silly. YOU ARE NOT A TIME LORD.')
if (naxes ==4):  

    print('Your image has 4 dimensions. This is a bit daft, but it could be worse.')
    print('This script requires data to be in the format [z,y,x] = [RA,Dec,vel]')
    print('The program will now assume the format is [1,z,y,x] and convert.')
    print('If your data has a different shape, you will have to convert it yourself.')

    print('Initial image shape :',image.shape)
    
        
    # The obvious way to produce a new file with modified data would simply be :
    #pyfits.writeto('NGC628_3Axes.fits',image,header)
    # But this gives a strange bug on Windows - it writes only the header data to the file and then
    # Python crashes. Instead, we have to copy the old file and work directly on that one.
    newfitsfile = fitsprefix+'_3Axes.fits'
    shutil.copyfile(fitsfilename,newfitsfile)
    fitsfile.close()
    
    fitsfile = pyfits.open(newfitsfile, mode='update')
    image  = fitsfile[0].data
    header = fitsfile[0].header
    
    z = image.shape[1]	# No. channels					
    y = image.shape[2]	# No. x pixels
    x = image.shape[3]	# No. y pixels
    
    image = numpy.reshape(image,[z,y,x])
    fitsfile[0].data = image
       
    print('Converted image shape :',image.shape)
    
    # Update the file with the new data
    fitsfile.flush()
    
    fitsfile.close()

    
    
    
    
    
