# Scales the data, normalising by the data range in each spectral channel. Useful for data with structure on large
# spatial scales which vary in dynamic range from channel to channel, e.g. galactic HI data.

import math
import numpy
from astropy.io import fits as pyfits
import os
import sys

# *** USER-DEFINED PARAMETERS ***
fitsfilename = 'GALFAsubset.fits'
# Set the fractional range to normalise to, e.g. 0-1 means to the absolute minimum and maximum value in each channel
# It is often better to reduce this by a few percent to avoid the effects of extreme outliers
Smin = 0.05
Smax = 0.95
# *** END OF USER-DEFINED PARAMETERS ***

FitsFile = pyfits.open(fitsfilename)

image = FitsFile[0].data
header =FitsFile[0].header

sizez = image.shape[0]
sizey = image.shape[1]
sizex = image.shape[2]


# Create an array to hold the values for the new file
newimage = numpy.zeros((sizez,sizey,sizex))

print('Creating a normalised cube...')
for i in range(0,sizez):
	sys.stdout.write('\r')
	sys.stdout.write('Processing channel '+str(i)+' of '+str(sizez))
	sys.stdout.flush()

	imslice=image[i,:,:]

	# Numpy's percentile doesn't ingore nans, so we need an array without nans
	#immask = imslice[np.logical_not(np.isnan(imslice))]


	minl_clip = numpy.nanpercentile(imslice,Smin*100.0)
	maxl_clip = numpy.nanpercentile(imslice,Smax*100.0)

	if minl_clip < 0.0:
		minl_clip = 0.0  

	drange = maxl_clip - minl_clip

	newslice = (imslice - minl_clip) / drange

	newimage[i,:,:] = newslice


newfitsfile = fitsfilename.split('.fits')[0]+'_norm.fits'

pyfits.writeto(newfitsfile, newimage, header=header)

print('')
print('Done ! The new cube is ',str(newfitsfile))

FitsFile.close()
