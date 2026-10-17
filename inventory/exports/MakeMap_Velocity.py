# Creates a velocity map (moment 1) of an object specified in the Analysis script

# Script executed by : GenerateRegionMapButton.py

import bpy
import numpy
import os
import MakeMap_File
import imp
imp.reload(MakeMap_File)    # Refresh in case any changes
from MakeMap_File import makecolourimage
import warnings

# Suppress invalid value warnings
warnings.filterwarnings("ignore", message="invalid value")


# Get the directory where the .blend file is
blenddir = bpy.path.abspath("//")

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props


# Get the object set in the Analysis script
thisob = bpy.data.objects[AP.regobaxes]

print('Creating velocity map of',thisob.name)

# Get the Blender coordinates of the object so we can extract a subset cube
# Unlike the case of the SDSS maps, which can be set correctly in the object creation subroutine, we need these values here
# since flux and velocity maps can't just be scaled to the original object size - they're dependent on the region of the FITS
# cube extracted
ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisob)


# Set directories and names
subdir = '/VelocityMaps/'
subdirname = 'VelocityMaps'
obext  = '_VelocityMap'  
printname = 'velocity' 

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


# Open the FITS file itself to extract data
FitsFile = pyfits.open(AP.analysis_fullfilename)
image = FitsFile[0].data

# Create a blank slice and use it to create a moment 0 map, needed for the velocity map. Simple procedure : just add up each
# channel.
# No need to scale this by the velocity resolution, unlike the integrated flux map
slice = numpy.zeros((yrange,xrange))
	
for i in range(minchannel,maxchannel):
    slice = slice+image[i,mapminy:mapmaxy,mapminx:mapmaxx]

# Now we can create the velocity map (moment 1)	
# Create another blank image to hold the sum of intensity*velocity
sumIV = numpy.zeros((yrange,xrange))
    
for i in range(minchannel,maxchannel):
    # Set the GUI pixel value. It automatically accounts for the cube stretching
    bpy.data.scenes['Blender Data'].analysis_props.zz = i
    # Run the WhereAmI script...
    exec(bpy.data.texts['WhereAmI.py'].as_string())
    # ... in order to get the current velocity
    vel = bpy.data.scenes['Blender Data'].analysis_props.wcvel
    # Now we can sum intensity+velocity
    sumIV = sumIV + (image[i,mapminy:mapmaxy,mapminx:mapmaxx]*vel)
                            
    # If we're at the first or last channel, store the velocities - we'll need these if we use normalisation
    if i == minchannel:
        maxvel = vel
    if i == maxchannel - 1:
        minvel = vel
                            
# Finally we compute the velocity map itself
slice = sumIV / slice

# We're done with the FITS file now
FitsFile.close()


# For flux maps, the user needs to know the values computed from the map itself. However this gives utterly lousy results for
# velocity maps, likely due to extreme outliers. More useful to report the actual velocity range of the region
print('Minimum, maximum velocity :',round(minvel,3),round(maxvel,3))
                    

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
    velrange = maxvel - minvel
    slicemax_corrected = (velrange*AP.cmax) + minvel
    slicemin_corrected = (velrange*AP.cmin) + minvel
                            
    print('Normalised data range corresponds to',round(slicemin_corrected,3),',',round(slicemax_corrected,3),'in original data.')
    
    cimslice = (slice - slicemin_corrected)/(slicemax_corrected - slicemin_corrected)
    # Set data outside the limits to be completely saturated or absent. If we don't do this, the image plotting convention
    # will cycle the colours, giving an extremely strange result !
    cimslice[cimslice < 0.0] = 0.0
    cimslice[cimslice > 1.0] = 1.0   
    
# Case 3 - Actual, logarithmic values. Since velocity values may all be negative, for mapping purposes we need to ensure
# they're all positive. So first translate values, then take logs of both input values and the slice
if AP.mappingmode == 'actual' and AP.log_maps == True:
    # Shift data values by lowest velocity plus 1.0
    slicemin_corrected = AP.cmin + abs(minvel) + 1.0
    slicemax_corrected = AP.cmax + abs(minvel) + 1.0
    slice = slice + abs(minvel) + 1.0
    # Now we can do the logarithmic conversion
    slice = numpy.log10(slice)
    slicemin_corrected = numpy.log10(slicemin_corrected)
    slicemax_corrected = numpy.log10(slicemax_corrected)
    
    # Now we can do the scaling, as usual
    cimslice = (slice - slicemin_corrected)/(slicemax_corrected - slicemin_corrected)
    # Set data outside the limits to be completely saturated or absent. If we don't do this, the image plotting convention
    # will cycle the colours, giving an extremely strange result !
    cimslice[cimslice < 0.0] = 0.0
    cimslice[cimslice > 1.0] = 1.0
    
# Case 4 - Normalised, logarithmic values. Normalise first, then take logs
if AP.mappingmode == 'norm' and AP.log_maps == True:
    velrange = maxvel - minvel
    # Shift data values by lowest velocity plus 1.0
    slicemin_corrected = (velrange*AP.cmax) + minvel + abs(minvel) + 1.0
    slicemax_corrected = (velrange*AP.cmin) + minvel + abs(minvel) + 1.0
    slice = slice + abs(minvel) + 1.0
    # Now we can do the logarithmic conversion
    slice = numpy.log10(slice)
    slicemin_corrected = numpy.log10(slicemin_corrected)
    slicemax_corrected = numpy.log10(slicemax_corrected)
    
    # Now we can do the scaling, as usual
    cimslice = (slice - slicemin_corrected)/(slicemax_corrected - slicemin_corrected)
    # Set data outside the limits to be completely saturated or absent. If we don't do this, the image plotting convention
    # will cycle the colours, giving an extremely strange result !
    cimslice[cimslice < 0.0] = 0.0
    cimslice[cimslice > 1.0] = 1.0
        
    # We need the final cimslice to have [0..1]
    # What do I want to happen when the button is pressed ?
    # User enters min/max values in range [0..1]. These are then converted to the fractional velocity range values. The image
    # is displayed over that velocity range with a logarithmic scale.
    # So this is ALMOST identical to the actual logarithmic case. The ONLY difference is computing the minimum/maximum
    # velocities, which are not input directly.  
    

# Convert the slice to colour, using the function from the MakeMap_File script 
colimage = makecolourimage(cimslice) 

# Save to an external file
colimage.save(blenddir+subdir+str(imname))

# Set the image filename as a property, so the Analysis script can process it
AP.mapimagefilename = blenddir+subdir+str(imname)

# No need to return anything. Knowing the path of the file to load, the image can be loaded in Blender in the main Analysis
# script

