# Script to fix common problems with FITS files that prevent compatibility with FRELLED, specifically :
# 1) Long HISTORY entries in the header. These aren't fatal, but can make some operations extremely slow,
# especially importing and exporting regions. It seems this is an astropy bug, so the only solution is to
# trim the header.
# 2) Data with four axes. Although it's probably possible to have the scripts access 4D arrays, it's
# easier to just reshape them.

# USING THE SCRIPT
# Simply specify the value of "thisfile" immediately below and run the script. It will output a new,
# corrected file with the extension _FFF (FRELLED Fixed File), leaving the original file untouched. 
# This new file is given a single HISTORY entry that specifies the file is safe for FRELLED to use.
# Optionally, the name of the output file can be set manually.

import numpy
import astropy
from astropy.io import fits as pyfits

# USER NEEDS TO SET THIS PARAMETER AND NOTHING ELSE
thisfile = 'MyFITSFile.fits'
# END OF USER-ADJUSTABLE PARAMETERS 



# MAIN SCRIPT    
basename = thisfile.split('.')[0]
	
fitsfile = pyfits.open(thisfile)
header = fitsfile[0].header
image  = fitsfile[0].data


# Check the header for a compatibility flag. If it has this, we can assume it's safe to use and no further actions are needed
compatiblefile = False
for i in range(len(header['HISTORY'])):
	if 'FRELLED-compatible file' in header['HISTORY'][i]:
		compatiblefile = True
        

# If the file does not have the compatibility flag, it doesn't necessarily need adjusting. We only need to do anything if there
# are excessive HISTORY entries or there are four axes instead of three
if compatiblefile == False:
	if len(header['HISTORY']) < 100 and header['NAXES'] == 3:
		compatiblefile = True
        

if compatiblefile == True:
	print('File is likely compatible with FRELLED. Nothing to be done. If this')
	print('message is given in error, please get in touch !')
	

# Now if the file is still not deemed compatible, then we need to edit it
if compatiblefile == False:    
	# First, remove all HISTORY entries from the header. Long HISTORY entries can cause extremely inconvenient slowdowns with 
	# both astropy and spectral_cube, which can be extremely irritating when running operations in a loop (e.g. plotting axes,
	# importing and exporting multiple regions).
	print('Removing all HISTORY entries...')
	if 'HISTORY' in header:
		del header['HISTORY']

	# Next, reshape from 4 to 3 axes
	newimage = image
	if header['NAXIS'] == 4:
		print('Reshaping to 3 axes...')
		z = image.shape[1]	# No. channels					
		y = image.shape[2]	# No. x pixels
		x = image.shape[3]  
    
		newimage = numpy.reshape(image,[z,y,x])
    
	# Add a new entry to the header so we know it's now FRELLED-compatible
	header['HISTORY'] = 'FRELLED-compatible file'
    
	# Finally we can save the FRELLED Fixed File
	print('Writing new file...')
	NewFitsFile = pyfits.writeto(basename+'_FFF.fits', data=newimage, header=header)
	print('Done ! New file is',basename+'_FFF.fits'+', please use this in FRELLED')
	print('instead of your original file.')
    
fitsfile.close()    
	
	
