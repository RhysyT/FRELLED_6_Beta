# Calculate the total flux within a specified region of arbitray geometry.

# Standalone script not called by any of the others. Must be run manually.

# EXPERIMENTAL VERSION. Attempts to compute the flux within an arbitrary volume, not just simple cuboids.
# ARCHIVED VERSION, DOESN'T WORK WELL, BUT CODE MAY BE USEUFL. Code is NOT guaranteed to actually work if un-commented, user
# must really know what they're doing !
# Tries to use a boolean intersection on multiple grids. That is, it creates a series of "grid" meshes that are then cut using
# Booleans to - in principle - give a fully-sampled pixelated volume. Sadly this doesn't work though (I was especially pleased
# with the ingenuity of the idea, bugger !), Blender's boolean tools are flawed.

import bpy
import math
import numpy
import mathutils
from mathutils import Vector as Vector
from astropy.io import fits as pyfits
import imp

import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername


def CalculateSumFlux(region):
	# Preliminaries
	# Get current scene for linking and unlinking objects
	currentscene = bpy.context.scene
	
	# Change to the FITS Data scene to make this faster
	bpy.context.screen.scene = bpy.data.scenes['FITS Data']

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
	print('Computing points to include for region',region.name,'...')

	# First extract the section of the FITS file we need
	# Open the FITS file and get the image data
	FitsFile = pyfits.open(bpy.data.scenes['Blender Data'].analysis_props.analysis_fullfilename)
	image = FitsFile[0].data
	FitsFile.close()

	# Get the object coordinates and size
	ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(region)

	# Get the stretch factor and size of the cube. We'll need the size if we're using global colour space
	sizex, sizey, sizez, stretchfac = getstretch('allcubesize')
	    
	# Get the x,y range. These have to be integers. Since we don't want to alter the object itself, we'll also use these
	# values for positiong the map later on.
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
	#subcube = image[minchannel:maxchannel,mapminy:mapmaxy,mapminx:mapmaxx]

	# The above methods don't work very well, they give too many false positives. Blender's built-in boolean operator does a
    # much better job and it's very fast.
	# First, get the bounding box positions of the region (not merely the dimensions as these may not relate well to the
    # object's origin).
	# Using code found on the internet returns each of the 8 points as a vector, convert this to a friendlier array :
	bbox_corners = [region.matrix_world * mathutils.Vector(corner) for corner in region.bound_box]
	bbox = numpy.asarray(bbox_corners)
	# This gives an array with columns x, y, z, so we can easily extract the minimum and maximum values. Lowest values are
    # rounded down,
	# highest values rounded up, to make extra sure that the point cloud will completely enclose the target object.
	# As usual, we swap the Blender Z/Y convention, effectively treating Blender coordindates as x, z, y
	xpmin = int(min(bbox[0:8,0]))
	xpmax = math.ceil(max(bbox[0:8,0]))
	ypmin = int(min(bbox[0:8,2]))
	ypmax = math.ceil(max(bbox[0:8,2]))
	zpmin = int(min(bbox[0:8,1]))
	zpmax = math.ceil(max(bbox[0:8,1]))
	# No need to convert z to channels yet. For creating the point cloud we only need to ensure that the vertices span the
    # region object, we
	# worry about channels later.

	# Get the number of subdivisions
	nxdiv = (xpmax - xpmin) + 1
	nydiv = (ypmax - ypmin) + 1

	# Create the grid (automatically deslects everything else)
	bpy.ops.mesh.primitive_grid_add(x_subdivisions=nxdiv, y_subdivisions=nydiv)

	# Position the grid
	gridob = bpy.context.selected_objects[0]
	# For the X/Y coordinates, Blender position and FITS index are identical
	gridob.location[0] = (float(xpmin) + float(xpmax))/2.0
	gridob.location[2] = (float(ypmin) + float(ypmax))/2.0
	# For the Z coordinate we need to account for the stretch factor : Z_pixel = Z_channel * stretchfac. 
	# We already know Z_pixel (the Blender coordinate), but we should convert this to channel value, round it down to the
    # nearest integer
	# and then convert back to Blender pixel coordinate.
	zchn = zpmin / stretchfac
	zchn = int(zchn)
	zpix = float(zchn) * stretchfac
	gridob.location[1] = zpix
	
	# Name the grid according to the region and the channel. We need a clear naming syntax so we can select all the grids 
    # later on.
	gridob.name = region.name+'_grid_'+str(zchn).zfill(2)
	
	# Rotate it
	gridob.rotation_euler[0] = numpy.radians(90.0)

	# Set X and Y scale
	gridob.scale[0] = (xpmax - xpmin)/2.0
	gridob.scale[1] = (ypmax - ypmin)/2.0
	
	# We know that this has correctly set up the basic grid with vertices all at integer positions. Next we need to :
	# - Duplicate this grid, placing at the different channel positions (stretched according to the data display)
	# - Join all the grids
	# - Apply Location and Scale so that local and global vertex positions will be the same, this just makes things a bit
    # easier
	# - Create a new vertex group and all the vertices
	# - Use the boolean Intersect modifier to reduce the point cloud to only the points inside the region
	# - Remove any vertices not in the original group (these will be points the Intersect modifier generated to define the
    # edge)
	# - Convert the vertex positions into FITS pixel positions, accounting for stretching of the channels
	# - Do the summation !
	while zpix < zpmax:
		# Duplicate the selected grid, automatically selects it and deselects everything else
		bpy.ops.object.duplicate()
		gridob = bpy.context.selected_objects[0]
		
		zchn = zchn + 1
		zpix = float(zchn) * stretchfac
		gridob.location[1] = zpix
		
		gridob = region.name+'_grid_'+str(zchn).zfill(2)
		
	# Select all the grids and join them
	bpy.ops.object.select_all(action='DESELECT')
	for ob in bpy.data.objects:
		if region.name in ob.name and '_grid_' in ob.name:
			ob.select = True
	bpy.ops.object.join() 
	
	# Rename the new complete set of vertices
	pointob = bpy.context.selected_objects[0]
	pointob.name = region.name+'_pointcloud'
	
	# Apply location and scaling, to ensure local and global vertex coordinates are the same
	bpy.ops.object.transform_apply(location=True, scale=True)
	
	# Add a new vertex group, has to be done in edit mode
	bpy.ops.object.mode_set(mode='EDIT')
	bpy.ops.object.vertex_group_add()
	bpy.ops.object.mode_set(mode='OBJECT')
	# Name the vertex group, just because this seems like a good idea
	pointob.vertex_groups[0].name = 'Original'
	
	# Bizarrely, selecting vertices needs to be done in object mode, so select all vertices so we can add them to the group
	#for i in range(0,len(pointob.data.vertices)):
	#	pointob.data.vertices[i].select = True
	# Actually we can do this with a one-line command in edit mode, so let's do that instead
	
	# Now we go to edit mode and assigng the vertices to the group. This is probably not the best way to do it (won't work if
    # we have multiple vertex groups), but it should be good enough here
	bpy.ops.object.mode_set(mode='EDIT')
	bpy.ops.mesh.select_all(action='SELECT')
	bpy.ops.object.vertex_group_assign()
	bpy.ops.object.mode_set(mode='OBJECT')
			
	# Now we add a boolean intersection modifer, to remove all points outside the target region
	bpy.ops.object.modifier_add(type='BOOLEAN')
	# The default parameters and name are fine, we just need to set the target object
	pointob.modifiers['Boolean'].object = region
	# Apply the modifer
	#bpy.ops.object.modifier_apply(apply_as='DATA')
	bpy.ops.object.modifier_apply(modifier='Boolean')
	
	# And finally, remove all the vertices NOT in the original group
	bpy.ops.object.mode_set(mode='EDIT')
	bpy.ops.mesh.select_all(action='DESELECT')
	bpy.ops.object.vertex_group_select()
	# Now invert selection...
	bpy.ops.mesh.select_all(action='INVERT')
	# Delete selection
	bpy.ops.mesh.delete(type='VERT')
	bpy.ops.object.mode_set(mode='OBJECT')
	
	
	# Now we can actually compute the sum. Use a subcube to make this faster. Already have the pixels but still need to
    # compute the channels :
	zchnmin = int(float(zpmin) / stretchfac)
	zchnmax = int(float(zpmax) / stretchfac)
	rawsum = 0.0
	
	subcube = image[zchnmin:zchnmax,ypmin:ypmax,xpmin:xpmax]
	
	print('Computing sum...')
	print('Subcube shape :',subcube.shape)
	print
	# Go through every vertex in the point cloud, convert the vertex coordinate to FITS pixel position, and extract the value
	rawsum = 0.0
	pointmesh = pointob.data
	for i in range(len(pointmesh.vertices[:])):
		vert = pointmesh.vertices[i]
		xp = int(vert.co.x) - xpmin
		yp = int(vert.co.z) - ypmin
		zc = int(vert.co.y / stretchfac) - zchnmin
		
		print(xp, yp, zc)
		
		# Vertex global and local coordinates are NOT the same still !!!
		
		value = subcube[zc, yp, xp]
		if numpy.isnan(value) == False:
			rawsum = rawsum + value
			

	# Compute raw sum
	#rawsum = numpy.nansum(subcube)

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
	
	# Change back to the original scene
	bpy.context.screen.scene = currentscene
	
	# Link the point cloud object to this scene
	currentscene.objects.link(pointob)