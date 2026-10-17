# Calculate the total flux within a specified region, assuming a regular, non-rotated cuboid. Arbitray meshes are handled by
# MakeMap_SumFlux4.py

# Script executed by : FRELLEDAnalysis.py

import bpy
import imp
import math

# Internal scripts imported as functions
import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import MakeMap_File
imp.reload(MakeMap_File)
from MakeMap_File import getcolour

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import SumCorrect
imp.reload(SumCorrect)
from SumCorrect import summcorrectionfactors


# Preliminaries
# Get current scene for linking and unlinking objects
scn = bpy.context.scene

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Get the name of the current object
regionname = AP.regobaxes

# Get list of the selected regions
reglist = selectedregions()

# Get the region object itseelf
region = bpy.data.objects[regionname]


# Do the summation
print('Summing flux for',regionname,'...')

# First extract the section of the FITS file we need
# Open the FITS file and get the image data
FitsFile = pyfits.open(bpy.data.scenes['Blender Data'].analysis_props.analysis_fullfilename)
image = FitsFile[0].data
FitsFile.close()

# Get the object coordinates and size
ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(region)

# Get the stretch factor and size of the cube. We'll need the size if we're using global colour space
sizex, sizey, sizez, stretchfac = getstretch('allcubesize')
    
# Get the x,y range. These have to be integers. Since we don't want to alter the object itself, we'll also use these values
# for positiong the map later on.
# Need to round lowest values UP, otherwise will be extracting a cubelet that extends outside the region
mapminx = math.ceil(ox - (osx/2.0))
mapminy = math.ceil(oz - (osz/2.0))
# Highest values rounded down to stay within the region
mapmaxx = int(ox + (osx/2.0))
mapmaxy = int(oz + (osz/2.0))
    
xrange = mapmaxx - mapminx
yrange = mapmaxy - mapminy
    
# Channel numbers (for velocity maps) can only be integers, again rounding the lowest value up and the highest value down
minchannel = math.ceil((oy - (osy/2.0))/stretchfac)
maxchannel = int((oy + (osy/2.0))/stretchfac)

# We can now get the region of the image data we want to plot
subcube = image[minchannel:maxchannel,mapminy:mapmaxy,mapminx:mapmaxx]

# Compute raw sum
rawsum = numpy.nansum(subcube)

# Get the correction factors for velocity resolution and beam size/shape
vres, Athat, Vgbem = summcorrectionfactors()

print('Raw sum of values = ', rawsum)	# Raw summation
print('CORRECTED VALUES - READ THIS BEFORE USING !')
print('Corrected values assume units of flux are Jy and velocity is in m/s.')
print('Beam correction requires the BMAJ and BMIN parameters in the FITS header.')
print('If in any doubt about these, do not use the corrected values !')
print('Corrected for velocity width = ', rawsum*vres, ' Jy km/s')
print('Corrected for tophat beam = ',(rawsum*vres)/Athat, ' Jy km/s')
print('Corrected for gaussian beam = ',(rawsum*vres)/Vgbem, 'Jy km/s')
print('')

print('Region statistics :')
print('Minimum : ', numpy.nanmin(subcube))
print('Maximum : ', numpy.nanmax(subcube))
print('Mean    : ', numpy.nanmean(subcube))
print('Median  : ', numpy.nanmedian(subcube))
print('rms : ', numpy.nanstd(subcube))