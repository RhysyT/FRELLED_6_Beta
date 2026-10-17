# Checks if the region named proposed in the GUI box uses protected values that would cause a potential conflict 

# Script imported as function(s) in FRELLEDAnalysis.py

import bpy

def checkname(mode):
	# Simplify syntax
	AP = bpy.data.scenes['Blender Data'].analysis_props
	
	# Return the status of the name at the end. Presume good by default, only set to False if necessary
	namecheck = True
	
	# Two different modes, so two different lists of protected names. First, in the usual mode of adding regions via button :
	if mode == 'regular':
		protectednames = ['RegionWire', \
		'RegionSolid', \
		'Region', \
		'_', \
		'Renzogram', \
		'FluxMap', \
		'RGB', \
		'VelocityMap', \
		'IntegratedFluxContours', \
		'PeakFluxMap', \
		'PeakFluxContours', \
		'Empty', \
		'3D', \
		'2D', \
		'XY', \
		'XZ', \
		'ZY', \
		'SpecialCubes', \
		'Image', \
		'heightfield']
		
	# Second, if we're importing them for a file. The difference is that in this case we don't need to check for underscores or
	# the Region keyword as they're very likely to contain both of these !
	if mode == 'import':
		protectednames = ['Renzogram', \
		'FluxMap', \
		'RGB', \
		'VelocityMap', \
		'IntegratedFluxContours', \
		'PeakFluxMap', \
		'PeakFluxContours', \
		'Empty', \
		'3D', \
		'2D', \
		'XY', \
		'XZ', \
		'ZY', \
		'SpecialCubes', \
		'Image', \
		'heightfield']
	
	for name in protectednames:
		if name in AP.region_prefix:
			print('Error, cannot use the name "'+str(name)+'" in a region !')
			print('This is reserved for use in the FRELLED code and would cause a horrible mess.')
			
			namecheck = False
			
	return namecheck
	