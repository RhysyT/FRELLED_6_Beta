# Creates an integrated flux map of an object specified in the Analysis script

# Script executed by : GenerateRegionMapButton.py

import bpy
import numpy
import os
import MakeMap_File
import imp
imp.reload(MakeMap_File)    # Refresh in case any changes
from MakeMap_File import makecolourimage
import warnings

# Script imported as function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

# Suppress invalid value warnings
warnings.filterwarnings("ignore", message="invalid value")

# Get the directory where the .blend file is
blenddir = bpy.path.abspath("//")

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props


# Get the object set in the Analysis script
thisob = bpy.data.objects[AP.regobaxes]

print('Creating integrated flux map of',thisob.name)

# Get the Blender coordinates of the object so we can extract a subset cube
# Unlike the case of the SDSS maps, which can be set correctly in the object creation subroutine, we need these values here 
# since flux and velocity maps can't just be scaled to the original object size - they're dependent on the region of the FITS 
# cube extracted
ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisob)


# Set directories and names
subdir = '/FluxMaps/'
subdirname = 'FluxMaps'
obext  = '_FluxMap'
printname = 'integrated flux'  

mapname = thisob.name.split('_Region')[0]+obext
imname = mapname+'.png'


# Create a directory to hold the images if none exists
if os.path.isdir(subdirname) == False:
    os.mkdir(subdirname)

# Just in case something goes wrong with creating the image, remove exisitng image first - prevents it from being re-used 
# incorrectly
if os.path.exists(blenddir+subdir+str(imname)):
    os.remove(blenddir+subdir+str(imname))
    
        
# Also try and remove the existing map object and its associated materials and textures (which are given the same name as the 
# object)
if bpy.data.textures.get(mapname) is not None:
    oldtex = bpy.data.textures.get(mapname)
    oldtex.name = '*****'
if bpy.data.materials.get(mapname) is not None:
    oldmat = bpy.data.materials.get(mapname)
    oldmat.name = '*****'
if bpy.data.objects.get(mapname) is not None:
    oldmap = bpy.data.objects.get(mapname)
    oldmap.name = '*****'
    # Remove the object from all the scenes it's linked to
    for objectscene in oldmap.users_scene:
        objectscene.objects.unlink(oldmap)


# Get the x,y range. These have to be integers. Since we don't want to alter the object itself, we'll also use these values
# for positiong the map later on.
# Have to round minimum values UP and maximum values DOWN to ensure cubelet is definitely within the region
mapminx = math.ceil(ox - (osx/2.0))
mapmaxx = int(ox + (osx/2.0))
mapminy = math.ceil(oz - (osz/2.0))
mapmaxy = int(oz + (osz/2.0))

xrange = mapmaxx - mapminx
yrange = mapmaxy - mapminy

# Channel numbers can only be integers
minchannel = math.ceil((oy - (osy/2.0))/stretchfac)
maxchannel = int((oy + (osy/2.0))/stretchfac)


# Get the velocity resolution from the ASCII fits header. We'll need this for the correct integrated flux units.
fitsheadname = getheadername()
fitshead = open(fitsheadname,'r')
vres = 1.0  # Safe default. Correct units are not an asbolute requirement for this
for line in fitshead:
    if 'CDELT3' in line:
        vres = float(line.split('=')[1])
fitshead.close()

# Normally integated flux units are Jy km/s, while velocity resolution is in m/s. In the header this can be negative, but for
# integration it must be positive
vres = abs(vres) / 1000.0


# Open the FITS file itself, to extract data and create the moment 0 map
FitsFile = pyfits.open(AP.analysis_fullfilename)
image = FitsFile[0].data

# Create a blank slice and use it to create the moment map. Simple procedure : just add up each channel.
slice = numpy.zeros((yrange,xrange))

# Much better if we use nansum to sum the array channel by channel !
slice = numpy.nansum(image[minchannel:maxchannel, mapminy:mapmaxy, mapminx:mapmaxx],axis=0)
		
#for i in range(minchannel,maxchannel):
#    slice = slice+image[i,mapminy:mapmaxy,mapminx:mapmaxx]
    
# We can now operate on the slice as a standalone array
FitsFile.close()


# Convert to integrated flux units
slice = vres*slice
                    
# Get the minimum and maximum values of the slice. It's helpful to report these to the user, so that if they begin by
# normalising, they'll have some absolute values they can use in the future
minslice = numpy.nanmin(slice)
maxslice = numpy.nanmax(slice)
# But these can be strongly affected by extreme outliers, so taking the 95% range may be more useful
goodminslice = numpy.nanpercentile(slice, 5.0)
goodmaxslice = numpy.nanpercentile(slice, 95.0)
                    

print('Minimum, maximum values in integrated flux map :',round(minslice,3),round(maxslice,3))
print('Warning ! Minimum and maximum can be strongly influenced by extreme outliers.')
print('5-95% range :',round(goodminslice,3), round(goodmaxslice,3))
print('')


# SCALE THE SLICE
# For matplotlib processing the slice needs to have values [0..1] (actually scaled to [0..255] but this is done later)
# Case 1 - Actual, linear values. Just use the values directly.
if AP.mappingmode == 'actual' and AP.log_maps == False:
    cimslice = (slice - AP.cmin)/(AP.cmax - AP.cmin)
    # Set data outside the limits to be completely saturated or absent. If we don't do this, the image plotting convention 
    # will cycle the colours, giving an extremely strange result !
    cimslice[cimslice < 0.0] = 0.0
    cimslice[cimslice > 1.0] = 1.0
    
# Case 2 - Normalised, linear values. Need to correct : "normalised" here means fraction of the maximum value.
if AP.mappingmode == 'norm' and AP.log_maps == False:
    slicerange = maxslice - minslice
    slicemax_corrected = (slicerange*AP.cmax) + minslice
    slicemin_corrected = (slicerange*AP.cmin) + minslice
                            
    print('Normalised data range corresponds to',str(round(slicemin_corrected,3))+',',round(slicemax_corrected,3),'in original data.')
    
    cimslice = (slice - slicemin_corrected)/(slicemax_corrected - slicemin_corrected)
    # Set data outside the limits to be completely saturated or absent. If we don't do this, the image plotting convention 
    # will cycle the colours, giving an extremely strange result !
    cimslice[cimslice < 0.0] = 0.0
    cimslice[cimslice > 1.0] = 1.0   
    
# Case 3 - Actual, logarithmic values. Simple correction, just take logs of both input values and the slice
if AP.mappingmode == 'actual' and AP.log_maps == True:
    # First convert everything to logs
    slice = numpy.log10(slice)
    slicemax_corrected = numpy.log10(AP.cmax)
    slicemin_corrected = numpy.log10(AP.cmin)
    
    # Now we can do the scaling, as usual
    cimslice = (slice - slicemin_corrected)/(slicemax_corrected - slicemin_corrected)
    # Set data outside the limits to be completely saturated or absent. If we don't do this, the image plotting convention 
    # will cycle the colours, giving an extremely strange result !
    cimslice[cimslice < 0.0] = 0.0
    cimslice[cimslice > 1.0] = 1.0
    
# Case 4 - Normalised, logarithmic values. Normalise first (guarantees values between 0 and 1) and then take logs.
if AP.mappingmode == 'norm' and AP.log_maps == True:
    slicerange = maxslice - minslice
    slicemax_corrected = (slicerange*AP.cmax) + minslice
    slicemin_corrected = (slicerange*AP.cmin) + minslice
                            
    print('Normalised data range corresponds to',round(slicemin_corrected,3),',',round(slicemax_corrected,3),'in original data.')
    
    slice = numpy.log10(slice)
    slicemax_corrected = numpy.log10(slicemax_corrected)
    slicemin_corrected = numpy.log10(slicemin_corrected)
    
    cimslice = (slice - slicemin_corrected)/(slicemax_corrected - slicemin_corrected)


# Convert the slice to colour, using the function from the MakeMap_File script 
colimage = makecolourimage(cimslice) 

# Save to an external file
colimage.save(blenddir+subdir+str(imname))

# Set the image filename as a property, so the Analysis script can process it
AP.mapimagefilename = blenddir+subdir+str(imname)

# No need to return anything. Knowing the path of the file to load, the image can be loaded in Blender in the main Analysis 
# script