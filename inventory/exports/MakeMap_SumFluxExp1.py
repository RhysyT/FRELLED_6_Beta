# Calculate the total flux within a specified region.

# Standalone script not called by any of the others. Must be run manually.

# EXPERIMENTAL VERSION. Attempts to compute the flux within an arbitrary volume, not just simple cuboids.
# ARCHIVED VERSION, DOESN'T WORK WELL, BUT CODE MAY BE USEUFL. Code is NOT guaranteed to actually work if un-commented, user
# must really know what they're doing !
# Two methods : 1) Calculate whether a vertex is inside the mesh or not (with three different approaches to do this)
# 2) Use a Boolean intersection to cut out point clouds

import bpy
import imp
import numpy
import math
import mathutils
from mathutils import Vector as Vector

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
#region = bpy.data.objects[regionname]
region = reglist[0]

print('Region = ',region)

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
# Modified from the original, cuboid-only version of SumFlux. Here we use the true object dimensions (its bounding box
# coordinates), not the simpler scale parameters
# Need to round lowest values UP, otherwise will be extracting a cubelet that extends outside the region
mapminx = math.ceil(ox - (wx/2.0))
mapminy = math.ceil(oz - (wz/2.0))
# Highest values rounded DOWN to stay within the region
mapmaxx = int(ox + (wx/2.0))
mapmaxy = int(oz + (wz/2.0))
    
xrange = mapmaxx - mapminx
yrange = mapmaxy - mapminy
    
# Channel numbers (for velocity maps) can only be integers, again rounding the lowest value up and the highest value down
minchannel = math.ceil((oy - (wy/2.0))/stretchfac)
maxchannel = int((oy + (wy/2.0))/stretchfac)

# For evaluating whether a pixel is in the original region, it's helpful to have the original pixel coordinates
xpmin = int(ox - (wx/2.0))
xpmax = int(ox + (wx/2.0))
ypmin = int(oy - (wy/2.0))
ypmax = int(oy + (wy/2.0))
zpmin = int(oz - (wz/2.0))
zpmax = int(oz + (wz/2.0))

# We can now get the region of the image data we want to plot
subcube = image[minchannel:maxchannel,mapminy:mapmaxy,mapminx:mapmaxx]

# Now we need to mask every pixel in the sub-cube which is not present in the original region, which may be an arbitrary
# volume.
# To do this, we consider each pixel in the bounding box around the region in the original cube and test whether it's inside 
# the region or not. If it isn't, we find the corresponding pixel in the sub-cube and set it to NaN.
TestFile = open('SumFluxTest.txt','w')
for xpix in range(xpmin,xpmax):
    for ypix in range(ypmin,ypmax):
        for zchn in range(zpmin,zpmax):
            # THREE DIFFERENT METHODS TO TEST IF A PIXEL IS INSIDE A MESH. NONE WORK SUFFICIENTLY WELL. ALL FOUND ON THE WEB.
#			# METHOD ONE. Gives a lot of false positives :
#			pixloc = mathutils.Vector((xpix, ypix, zchn))
#			pixloc = region.matrix_world.inverted() * pixloc

#			cpom = region.closest_point_on_mesh(pixloc)
#			vec = pixloc - cpom[1]
#			dot = cpom[1].dot(vec)

#			if dot < 0.0: TestFile.write(str(xpix)+' '+str(ypix)+' '+str(zchn)+' 1'+'\n')
#			else: TestFile.write(str(xpix)+' '+str(ypix)+' '+str(zchn)+' 0'+'\n')


#			# METHOD TWO
#			obj = region

#			p = mathutils.Vector((xpix, ypix, zchn))
#			p = obj.matrix_world.inverted() * p

#			max_dist = 1.84467e+19
#			result, point, normal, face = obj.closest_point_on_mesh(p, max_dist)
#			p2 = point-p
#			v = p2.dot(normal)
#			if v < 0.0: TestFile.write(str(xpix)+' '+str(ypix)+' '+str(zchn)+' 0'+'\n')
#			else: TestFile.write(str(xpix)+' '+str(ypix)+' '+str(zchn)+' 1'+'\n')		


			# Method 3:
			# Find the nearest point on the mesh and the nearest face normal
            pixloc = mathutils.Vector((xpix, ypix, zchn))
            target_pt_local = region.matrix_world.inverted() * pixloc
            
            _, pt_closest, face_normal, _ = region.closest_point_on_mesh(target_pt_local)

            # Get the target-closest pt vector
            target_closest_pt_vec = (pt_closest - target_pt_local).normalized()

            # Compute the dot product = |a||b|*cos(angle)
            dot_prod = target_closest_pt_vec.dot(face_normal)

            # Get the angle between the normal and the target-closest-pt vector (from the dot prod)
            angle = math.acos(min(max(dot_prod, -1), 1)) * 180 / math.pi

            # Allow for some rounding error
            tolerance = 0.02
            inside = angle < 90-tolerance
            
            if inside == True:
                TestFile.write(str(xpix)+' '+str(ypix)+' '+str(zchn)+' '+str(inside)+'\n')
			
			
TestFile.close()


# The above methods don't work very well, they give too many false positives. Blender's built-in boolean operator does a much 
# better job and it's very fast.
# First, get the bounding box positions of the region (not merely the dimensions as these may not relate well to the object's
# origin).
# Using code found on the internet returns each of the 8 points as a vector, convert this to a friendlier array :
#print('192 Region =',region)
#things =[bpy.data.objects['Name_001_Region'].matrix_world * mathutils.Vector(corner) for corner in bpy.data.objects['Name_001_Region'].bound_box]
#print(things)
#region = bpy.data.objects['Name_001_Region']
#bbox_corners = [region.matrix_world * mathutils.Vector(corner) for corner in region.bound_box]
#bbox = numpy.asarray(bbox_corners)
## This gives an array with columns x, y, z, so we can easily extract the minimum and maximum values. Lowest values are
## rounded down, highest values rounded up, to make extra sure that the point cloud will completely enclose the target object.
#xpmin = int(min(bbox[0:8,0]))
#xpmax = math.ceil(max(bbox[0:8,0]))
#ypmin = int(min(bbox[0:8,1]))
#ypmax = math.ceil(max(bbox[0:8,1]))
#zpmin = int(min(bbox[0:8,2]))
#zpmax = math.ceil(max(bbox[0:8,2]))
## No need to convert z to channels yet. For creating the point cloud we only need to ensure that the vertices span the region
## object, we worry about channels later.

## Get the number of subdivisions
#nxdiv = (xpmax - xpmin) + 1
#nydiv = (ypmax - ypmin) + 1

## Create the grid (automatically deslects everything else)
#bpy.ops.mesh.primitive_grid_add(x_subdivisions=nxdiv, y_subdivisions=nydiv)

## Position the grid
#gridob = bpy.context.selected_objects[0]
#gridob.location[0] = (float(xpmin) + float(xpmax))/2.0
#gridob.location[1] = (float(ypmin) + float(ypmax))/2.0
#gridob.location[0] = zpmin

## Rotate it
#gridob.rotation_euler[0] = numpy.radians(90.0)

## Set X and Y scale
#gridob.scale[0] = xpmax - xpmin
#gridob.scale[1] = ypmax - ypmin



# Compute raw sum
rawsum = numpy.nansum(subcube)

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