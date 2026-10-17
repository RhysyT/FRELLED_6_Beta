# Get the correction factors for converting the summed flux values, depending on if one wants to assume a tophat and/or 
# Gaussian beam, and correct for the velocity units

# Script imported as function(s) in MakeMap_SumFlux.py; MakeMap_SumFlux4.py; MakeMap_SumFlux5.py

import bpy
import imp
import math

# Internal script imported as function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername


def summcorrectionfactors():
    # Open the FITS header file
    fitsheadname = getheadername()
    fitshead = open(fitsheadname,'r')
        
    # Get essential header values for correction factors
    vres = 1.0
    bmaj = 1.0
    bmin = 1.0
    xpix = 1.0
    ypix = 1.0
    cdelt1 = 1.0
    cdelt2 = 1.0
    for line in fitshead:
        # Velocity resolution
        if 'CDELT3' in line:
            vres = abs(float(line.split('=')[1]))/1000.0    # Units are m/s, but integrated flux generally Jy km/s
        
        # Get beam size - check for fake value, otherwise use header value
        if 'BMAJ' in line:
            bmaj = abs(float(line.split('=')[1]))
            if bmaj == '0.0':
                bmaj = 1.0
        if 'BMIN' in line:
            bmin = abs(float(line.split('=')[1]))
            if bmin == '0.0':
                bmin = 1.0
    		
        # Get pixel scale - check for fake value, otherwise use header value
        if 'CDELT1' in line:
            cdelt1 = abs(float(line.split('=')[1]))
        if cdelt1 == '9999.0':
            xpix = 1.0
        else:
            xpix = abs(cdelt1)

        if 'CDELT2' in line:
            cdelt2 = abs(float(line.split('=')[1]))
        if cdelt2 == '9999.0':
            ypix = 1.0
        else:
            ypix = abs(cdelt2)

    			
    # If, after checking the full header, the pixel scales are confirmed to be different, warn the user that I don't like them
    if abs(xpix - ypix) > 0.01:
        print('WTF ? Your pixels are all wrong !')
        print('Using the x-pixel scale...')
            
    fitshead.close()


    # Now we can set the correction factors
    # Don't know direction of minor/major axes so call them 1 and 2	
    sigma1 = bmaj / (xpix * 2.0 * math.sqrt(2.0 * math.log(2.0)))
    sigma2 = bmin / (xpix * 2.0 * math.sqrt(2.0 * math.log(2.0)))
    	
    Athat = (math.pi)*(bmin/(xpix*2.0))*(bmaj/(xpix*2.0))	# Area of non-circular top hat beam in pixels^2
    Vgbem = 2.0*(math.pi)*sigma1*sigma2	# Volume of a non-circular guassian beam in pixels^3
    
    return(vres, Athat, Vgbem)	