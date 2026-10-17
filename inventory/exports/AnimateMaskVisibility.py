# Checks the positon of the mask objects and makes them invisible when appropriate, depending on the current frame and
# projection. Only needed in 2D mode (in 3D mode just makes them all visible, if needed)

# Script executed by : MainSetup.py (see bottom, initiates itself as a frame changed event handler)

import bpy
import ast

def animatemasks(scene):
	# Simplify syntax
	CP = bpy.data.scenes['Blender Data'].custom_props
	
	# Only do any of this if enabled
	if CP.check_masks == True:	
		# Disable modal views while this runs
		CP.use_modal_views = False

		# Only operate in 2D mode
		viewmode = bpy.context.scene
		
		# Well, also in 3D. But this is much simpler : just make every region visible. 2D mode is more complicated because it 
		# has to check if the current image plane intersects each region
		if viewmode.name == '3D' and CP.auto_hide == False:
			# Get a list of all regions present (not just the selected ones, as is usually the case in the other scripts)
			def allregions():
			    reglist = []
			    for ob in bpy.data.objects:
			        if ob.name.endswith('_RegionWire') or ob.name.endswith('_RegionSolid'):
			            reglist.append(ob)
			            
			    return reglist

			regions = allregions()


			# If a list of visibilities exists, use that to restore the original visibilities - this keeps the original
			# display mode (wireframe, solid, hybrid)
			# List is actually a string, so it has to be converted before we can use it
			if CP.mode_change == True and bpy.data.scenes['3D']['RegListVis'] != '[]':
				reglistvis = ast.literal_eval(bpy.data.scenes['3D']['RegListVis'])
				for entry in reglistvis:
					obj = bpy.data.objects[entry[0]]
					vis = entry[1]
					hdr = entry[2]
					obj.hide = vis
					obj.hide_render = hdr			
			
			# If the list doesn't exist, just unhide every region (this will give them all the hybrid display mode since both
			# soild and wirefame regions will be visible)
			if CP.mode_change == True and bpy.data.scenes['3D']['RegListVis'] == '[]':
				for regob in regions:
					regob.hide = False
					regob.hide_render = False
			
			# Reset mode_change so in future the script will run as normal		
			CP.mode_change = False
									

		# In 2D mode, the auto-hide parameter must be enabled. Certain operations change scene automatically, causing objects
		# to be hidden because they're not visible in the 2D scene and their visibility status is scene independent
		if viewmode.name == '2D' and CP.auto_hide == True:
			
			# Get a list of all wireframe regions present (not just the selected ones, as is usually the case in the other 
			# scripts).
			# We use the wire regions here as in 2D mode these may as well always be visible. We set visibility of the solids 
			# later.
			def allregions():
			    reglist = []
			    for ob in bpy.data.objects:
			        if ob.name.endswith('_RegionWire'):
			            reglist.append(ob)
			            
			    return reglist

			regions = allregions()

					
			for regob in regions:
				# Get the true size of each object
				xmin = regob.location[0] - (regob.dimensions[0]/2.0)
				xmax = regob.location[0] + (regob.dimensions[0]/2.0)
				ymin = regob.location[1] - (regob.dimensions[1]/2.0)
				ymax = regob.location[1] + (regob.dimensions[1]/2.0)
				zmin = regob.location[2] - (regob.dimensions[2]/2.0)
				zmax = regob.location[2] + (regob.dimensions[2]/2.0)
				
				# The currently visible layer tells us which projection we're examining
				viewlayers = bpy.data.scenes['2D'].layers
				projection = None
				if viewlayers[0] == True:
					projection = 'XY'	
				if viewlayers[1] == True:
					projection = 'XZ'
				if viewlayers[2] == True:
					projection = 'ZY'	
					
				# A mask object should be visible only if the currently visible image plane lies within its own boundaries
				# We need to explicitly assign this image plane object to be None, as otherwise it may not be assigned 
				# anything at all (i.e. in the case of being at a viewing angle where no projection is visible). Not being 
				# assigned a value is NOT the same as that value being None !
				imageplane = None
				if projection is not None:
					imageplane = bpy.data.objects.get('Image_'+projection+'_2D_000')
				
				if (imageplane is not None) and (projection is not None):
					# Because the plane is parented to an object for stretching, its ordinary .location parameters are set 
					# relative to the parent. We need the world coordinates instead, thus :
					implanex = imageplane.matrix_world.to_translation()[0]
					implaney = imageplane.matrix_world.to_translation()[1]
					implanez = imageplane.matrix_world.to_translation()[2]
					# (Though we only actually need y, since along the spectral coordinate is stretched) 
					
					if projection == 'XY':
						if (ymin <= implaney and ymax >= implaney):
							regob.hide = False
							regob.hide_render = False
						else:
							regob.hide = True
							regob.hide_render = True
							
					if projection == 'XZ':
						if (zmin <= imageplane.location[2] and zmax >= imageplane.location[2]):
							regob.hide = False
							regob.hide_render = False
						else:
							regob.hide = True
							regob.hide_render = True
							
					if projection == 'ZY':
						if (xmin <= imageplane.location[0] and xmax >= imageplane.location[0]):
							regob.hide = False
							regob.hide_render = False
						else:
							regob.hide = True
							regob.hide_render = True
							
				# Now that the visibility of the wireframe region has been determined, set the solid region's visibility. This 
				# is based on the x-ray status of the wireframe region.
				if regob.hide == False:
					# In wireframe mode, the wire region is shown with x-ray status
					if regob.show_x_ray == True:
						solidregion = bpy.data.objects[regob.name.split('Wire')[0]+'Solid']
						solidregion.hide = True						
					# In solid/hybrid mode, the wire region does not have x-ray enabled
					if regob.show_x_ray == False:
						solidregion = bpy.data.objects[regob.name.split('Wire')[0]+'Solid']
						solidregion.hide = False						

				# If the region is not visible at the current slice, hide the solid region
				if regob.hide == True:
					solidregion = bpy.data.objects[regob.name.split('Wire')[0]+'Solid']
					solidregion.hide = True											
						
		
		# Re-enable modal views, as long as we're not using heightfields
		if CP.use_heightfields == False:					
			CP.use_modal_views = True										
		
	
# Run the script every time the frame has changed        
bpy.app.handlers.frame_change_post.append(animatemasks)