# Get data levels in a FITS file via percentages, avoiding NaNs

# Script executed by : FRELLEDGUI.py

import bpy
import glob
import os
import numpy
import matplotlib
from astropy.io import fits as pyfits

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props

print('Finding data level... (may be slow for large files)')

print(CP.whichfitscut)

# Which FITS file we use depends on whether the user pressed the first or second cut button
if CP.whichfitscut == 'First':
    fitsfile = pyfits.open(CP.fullfilename)
if CP.whichfitscut == 'Second':
    fitsfile = pyfits.open(CP.secondfullfilename)
    

image =  fitsfile[0].data

# Arbitrary percentage cut
# If using the main FITS file, then set the main transparency values using the main cut level
if CP.whichfitscut == 'First':
    lcutlev = CP.lower_cut_slider
    ucutlev = CP.upper_cut_slider
    
    ldlev = numpy.nanpercentile(image,lcutlev)
    udlev = numpy.nanpercentile(image,ucutlev)
    
    CP.dmin = ldlev
    CP.dmax = udlev
    
    sigma = numpy.nanstd(image)
    
    print('Data range in standard deviations :')
    print('1 sigma =',sigma)
    print('2 sigma =',2.0*sigma)
    print('3 sigma =',3.0*sigma)
    print('4 sigma =',4.0*sigma)
    
    
# If using the secondary FITS file, then set the secondary values using the secondary cut level
# Set colours if using "colour" mode or transparency if using "volume" mode
if CP.whichfitscut == 'Second':
    cutlev = CP.second_cut_slider
    dlev = numpy.nanpercentile(image,cutlev)
    if CP.multivol_mode == 'Colour':
        CP.dcmmax =  dlev   
    if CP.multivol_mode == 'Volume':
        CP.mdmax = dlev 
        
# Close the FITS file to save memory
fitsfile.close()

print('Done !')
    

