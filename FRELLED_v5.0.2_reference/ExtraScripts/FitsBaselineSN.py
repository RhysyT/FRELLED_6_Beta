# Fits and subtracts an nth-order sigma-clipped polynomial, then optionally divides by the rms to return a S/N cube.
# This version uses the "robust" rms, which measures the median deviation of points from the median value, unlike
# the standard rms which uses the mean. This is more robust to outliers so should give more accurate results.

# The user can alter the name of the FITS file, the sigma clipping parameters (though the defaults are generally fine),
# and set whether to convert to S/N or not. If S/N conversion is enabled, the resulting cube "*_SN.fits" can only be
# used for visualisation and mapping, and should not be used for flux measurments.

# Additional processing scripts are available at http://www.rhysy.net/programs.html

import math
import numpy
from astropy.io import fits as pyfits
import os
import sys

# *** USER-DEFINED PARAMETERS ***
infile = 'AGESVC2_Virgo.fits'           # File name
clip = 2.0                              # Sigma clipping sigma level per iteration
niter =5                                # Sigma clipping number of iterations to use
order =2                                # Order of the polynominal to fit and subtract from the baseline
snfit = True                            # Whether the output data cube should be in S/N format (True) or the native flux units (False)
# *** END OF USER-DEFINED PARAMETERS ***

outfile = str(infile.split('.fits')[0])+str('_poly_')+str(order)+str('_SN.fits')

os.system('cls')

# Changes to the directory where the script is located
abspath = os.path.abspath(__file__)
dname = os.path.dirname(abspath)
os.chdir(dname)

FitsFile = pyfits.open(infile)

image = FitsFile[0].data
header =FitsFile[0].header

sizez = image.shape[0]
sizey = image.shape[1]
sizex = image.shape[2]

# Create an array to hold the channel numbers
channel = numpy.array([i for i in range(0,sizez)])


for xp in range(0,sizex):
    sys.stdout.write('\r')
    sys.stdout.write('Processing xpixel '+str(xp)+' of '+str(sizex))
    sys.stdout.flush()
    for yp in range(0,sizey):
        spectra = numpy.array(image[:,yp,xp])
		
        nanlist=[]
        for i in range(0,len(spectra)):
            if numpy.isnan(spectra[i]):
                nanlist.append(i)
		
        tempspec = numpy.delete(spectra,nanlist)
        tempchan = numpy.delete(channel,nanlist)
		
        # Create duplicate arrays to fit sigma-clipped polynomials
        #tempspec = numpy.array(spectra)
		
        if len(tempspec)>order :
            for i in range(0,niter):
                length = len(tempchan)
					
                # Fit a polynomial
                temppoly = numpy.polyfit(tempchan, tempspec,order)
                tempmodl = numpy.array([0.0 for k in range(0,length)])
				
                for f in range(0,order+1):
                    fn = float(-f + order)
                    tempmodl = tempmodl + temppoly[f]*pow(tempchan,fn)
					
                tempspec = tempspec - tempmodl
				
                rms = numpy.std(tempspec)
                av  = numpy.median(tempspec)

                # Find the location of values to remove
                deviants = numpy.where(abs(tempspec - av) > clip*rms)
				
                if (len(deviants)>0 and len(deviants) < length):
                    tempspec = numpy.delete(tempspec,deviants)
                    tempchan = numpy.delete(tempchan,deviants)
				
            # Fit a polynomial to the original spectrum, masking all deviant values
            poly = numpy.polyfit(tempchan,spectra[tempchan],order)
            model = numpy.array( [0.0 for k in range(0,len(spectra))])
            for f in range(0,order+1):
                fn = float(-f + order)
                model = model + poly[f]*pow(channel,fn)
			
            fitted = spectra - model
			
            # Get the robust rms, using the final masked spectrum
            medspec = numpy.median(fitted[tempchan])
            absdev = numpy.fabs(fitted[tempchan] - medspec)			# Fabs calculates an array of absolute values
            robrms = 1.4826 * numpy.median(absdev)				# See https://en.wikipedia.org/wiki/Median_absolute_deviation

            if snfit == True:
                image[:,yp,xp] = fitted / robrms
            if snfit == False:
                image[:,yp,xp] = fitted


FitsFile = pyfits.writeto(outfile, image, header=header)

	
