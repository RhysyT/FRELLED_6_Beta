# Animates existing heightfield objects, updating their vertices according to the current frame and corresponding slice of the
# FITS file
# The heightfield mesh is created in the GUI script (CP.use_heightfields - > enableheights_func -> EnableHeights.py, which 
# in turns calls CheckHeightObjects.py and CreateHeightObjects.py as functions. Those scripts ensure the mesh should have the
# correct number of vertices but this one includes its own checks just to be safe. All this script does is the actual vertex 
# displacement.

# Script executed by : MainSetup.py (see bottom, initiates itself as a frame changed event handler)

import bpy
import numpy
from astropy.io import fits as pyfits
from astropy.stats import sigma_clip
import warnings

# Internal script imported as a function
import imp
import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch


# Suppress the stupid warnings about invalid values
warnings.filterwarnings("ignore", message="Input data")
warnings.filterwarnings("ignore", message="invalid value")


def animateheight(scene):
	# Simplify syntax
	CP = bpy.data.scenes['Blender Data'].custom_props

	# Only operate if heightfields are enabled and we're in 2D mode
	if CP.use_heightfields == True and bpy.context.scene.name == '2D':

		# Get the stretch factor
		stretchfac = getstretch('onlystretch')

		# Simplify syntax
		CP = bpy.data.scenes['Blender Data'].custom_props

		# Check that everything's okay so we can proceed
		allgood = True

		# Check we're in 2D mode
		viewmode = bpy.context.scene

		if viewmode.name != '2D':
			print('Viewing mode must be 2D to use heightfields !')
			XY = False
			XZ = False
			ZY = False
			allgood = False

		if viewmode.name == '2D':
			# Get the currently visible projection
			XY = False
			XZ = False
			ZY = False
			
			projtest = bpy.data.scenes['2D'].layers
			proj = None
			
			if projtest[0] == True:
				XY = True
				proj = 'XY'
			if projtest[1] == True:
				XZ = True
				proj = 'XZ'
			if projtest[2] == True:
				ZY = True
				proj = 'ZY'	
				
			# From certain viewing angles, no projection may be visible
			if proj == None:
				allgood = False

			# We require the standard image plane to already exist. This is used as a source for scaling, rotation, and 
			# materials
			if allgood == True:
				sourcedobname = 'Image_'+proj+'_2D_000'
				sourceob = bpy.data.objects.get(sourcedobname)

			# Check the plane exists	
			if allgood == True:
				sourceob = bpy.data.objects.get(sourcedobname)
				if sourceob is None:
					print('No image plane present ! Please import the FITS file in the usual way before trying heightfields.')
					allgood = False
					
				if sourceob is not None:
					allgood = True
					
					
			# Open the FITS file to get the size parameters
			FitsFile = None
			if allgood == True:
				try:
					FitsFile = pyfits.open(bpy.data.scenes['Blender Data'].custom_props.fullfilename)
					image = FitsFile[0].data
					
					sizez = image.shape[0]  # No. channels
					sizey = image.shape[1]	# No. x pixels
					sizex = image.shape[2]	# No. y pixels
					
					# Normalise the image if we're going to be using logs or square root
					if CP.ScaleType == 'log' or CP.ScaleType == 'sqrt':
						immin = CP.dmin
						immax = CP.dmax
											
						image = (image - immin) / (immax - immin)
						
						# The built-in numpy routine to normalise the data just doesn't work properly
						#normimage = image / numpy.linalg.norm(image)
						#testimslice = image[15,:,:]
						
						#testfilefile = open('NormalisedSlice.txt','w')
						#for i in range(testimslice.shape[0]):
						#	for j in range(testimslice.shape[1]):
						#		testfilefile.write( str(i)+' '+str(j)+' '+str(testimslice[i, j]) +'\n')
						#testfilefile.close()
					
				except:
					allgood = False


			# Check that the heightfield object exists and has the correct number of vertices
			if allgood == True:
				heightfieldob = bpy.data.objects.get(sourcedobname+'_heightfield')
				
				if heightfieldob is None:
					print('Heightfield mesh missing ! Oh noes !')
					allgood = False
					
				# Correct number of vertices depends on which projection we're doing...
				if XY == True:
					sizeh = sizex
					sizev = sizey
				if XZ == True:
					sizeh = sizex
					sizev = sizez
				if ZY == True:
					sizeh = sizez
					sizev = sizey		
					
				if heightfieldob is not None:
					mesh = heightfieldob.data
					if len(mesh.vertices[:]) != (sizeh*sizev):
						print('Heightfield mesh has wrong number of vertices ! THIS SUCKS.')
						allgood = False
					

			# By this point we have guaranteed that the heightfield mesh exists and is correct. All we need to do is the 
			# displacement.			
			# Extract the image slice as an array
			if allgood == True:
				# Get current frame
				curframe = bpy.data.scenes['2D'].frame_current
				
				# Test if it's possible to extract a slice at the current frame (no need to account for stretching, use frame
				# numbers directly)
				if proj == 'XY':
					if curframe >= sizez:
						allgood = False
				if proj == 'XZ':
					if curframe >= sizey:
						allgood = False
				if proj == 'ZY':
					if curframe >= sizex:
						allgood = False	
						
				if allgood == False:
					print('Sorry, the current channel or slice exceeds the image boundaries in the current projection.')				
						
					
			if allgood == True:			
				# Extract the slice based on the projection and current frame (does not need stretching, this is applied only 
				# to the slice object position)
				# Image axes : ZYX
				if proj == 'XY':
					imslice = image[curframe,:,:]		
				if proj == 'XZ':
					imslice = image[:,curframe,:]		
				if proj == 'ZY':
					imslice = image[:,:,curframe]		
				
				
				# Process the slice according to the chosen scaling criteria
				# 1) Straightforward linear values. Displacement is scaled according to the sigma-clipped noise.
				if CP.ScaleType == 'linear':
					# Run sigma-clipping on the data for a reliable noise estimate
					clipped_image = sigma_clip(imslice, sigma=2, maxiters=5)
					
					# Scaling factor will be based on the standard variation of the data, so that 1sigma = 1 BU (multipled by
					# user's value)
					scalefac = CP.scaleheight/numpy.nanstd(clipped_image)
					
					# Median position used for NaNs (including edges) and edge pixels. Sigma_clip returns a masked array, with the clipped
					# values replaced with "--". Nanmedian cannot handle this so use ma.median instead (all NaNs will have 
					# been masked anyway, so no need to worry about them any more)
					medpos = numpy.ma.median(clipped_image)
				
				# 2) Logarithmic values	
				if CP.ScaleType == 'log':
					# Image and its slice have already been normalised, so all we have to do is take the logarithm
					imslice = numpy.log10(imslice)
				
				# 3) Square root transformation	
				if CP.ScaleType == 'sqrt':
					# Image and its slice have already been normalised, so all we have to do is take the square root
					imslice = numpy.sqrt(imslice)
								
				# 2, 3) continued
				if CP.ScaleType != 'linear':				
					# Run sigma-clipping on the data for a reliable noise estimate
					clipped_image = sigma_clip(imslice, sigma=2, maxiters=5)
					
					# Scaling factor will be based on the standard variation of the data, so that 1sigma = 1 BU (multipled by 
					# user's value)
					scalefac = CP.scaleheight/numpy.nanstd(clipped_image)
					
					# Median position used for NaNs (including edges) and edge pixels. Sigma_clip returns a masked array, with the clipped
					# values replaced with "--". Nanmedian cannot handle this so use ma.median instead (all NaNs will have 
					# been masked anyway, so no need to worry about them any more)
					medpos = numpy.ma.median(clipped_image)				
								
				
				# Go through the mesh vertices. Use the coordinates to find the position in the image slice array and get the 
				# corresponding flux value. Use this to set the vertical position.
				mesh = heightfieldob.data
				matrix = heightfieldob.matrix_world
				for i in range(len(mesh.vertices[:])):
					vert = mesh.vertices[i]
					
					# Need to convert local vertex positions to global 
					globvertcoord = heightfieldob.matrix_world * heightfieldob.data.vertices[i].co
					
					x = globvertcoord.x
					y = globvertcoord.z
					z = globvertcoord.y
					
					# Displacement depends on which projection we're doing...
					if XY == True:
						h = x
						v = y
					if XZ == True:
						h = x
						v = z / stretchfac
					if ZY == True:
						h = y
						v = z / stretchfac	
					
				
					# Ensure the vertex corresponds to an actual pixel position (end pixel problem)
					# I THINK this will work for all projections, since the image shape will always have the same fromat
					if int(h) < imslice.shape[1] and int(v) < imslice.shape[0]:
						if 'nan' not in str(imslice[int(v),int(h)]):
							# Displacement set to be positive or negative, depending on the typical viewing angle of each 
							# projection
							if XY == True:
								globvertcoord.y = -(scalefac*float(imslice[int(v),int(h)])) + (float(curframe) * stretchfac)
								vert.co = matrix.inverted() * globvertcoord
							if XZ == True:
								globvertcoord.z = (scalefac*float(imslice[int(v),int(h)])) + float(curframe)
								vert.co = matrix.inverted() * globvertcoord	
							if ZY == True:
								globvertcoord.x = (scalefac*float(imslice[int(v),int(h)])) + float(curframe)
								vert.co = matrix.inverted() * globvertcoord
						
						# Set NaNs to the median position, so they're not distracting
						if 'nan'  in str(imslice[int(v),int(h)]):		
							if XY == True:
								globvertcoord.y = -(scalefac*medpos) + (float(curframe) * stretchfac)
								vert.co = matrix.inverted() * globvertcoord
							if XZ == True:
								globvertcoord.z = scalefac*medpos + float(curframe)
								vert.co = matrix.inverted() * globvertcoord
							if ZY == True:	
								globvertcoord.x = scalefac*medpos + float(curframe)
								vert.co = matrix.inverted() * globvertcoord
					
					# Edge pixels (excluded from above by rounding)
					if round(h) >= imslice.shape[1] or round(v) >= imslice.shape[0]:
						if XY == True:
							globvertcoord.y = -(scalefac*medpos) + (float(curframe) * stretchfac)
							vert.co = matrix.inverted() * globvertcoord
						if XZ == True:
							globvertcoord.z = scalefac*medpos + float(curframe)
							vert.co = matrix.inverted() * globvertcoord
						if ZY == True:	
							globvertcoord.x = scalefac*medpos + float(curframe)
							vert.co = matrix.inverted() * globvertcoord					
                
                # Interestingly, we need to update the scene if Blender is started without the new dependency graph, but not
                # if the NDG is enabled. If it isn't and we don't update, the heightfield mesh is updated only the first time
                # the user activates it, leading to very strange behaviour !
				bpy.context.scene.update()

					
			# Close the FITS file
			FitsFile.close()
	
	
# Run the script every time the frame has changed        
bpy.app.handlers.frame_change_post.append(animateheight)
