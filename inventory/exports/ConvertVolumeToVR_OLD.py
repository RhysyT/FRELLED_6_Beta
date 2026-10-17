# DO NOT USE. This script has been replaced by a safer, faster, simpler version. Use 'ConvertVolumeToVR.py' instead ! This
# script is preserved only for archival purposes.

# Script for setting up the file for virtual reality conversion in Blender 2.91.
# WARNING : THIS SCRIPT WILL MAKE CRITICAL ALTERATIONS TO THE .BLEND FILE. DO NOT RUN ON FILES BEING USED FOR ANALYSIS !
# Better to first save the file with a new name and then run the script !

# VR conversion has to be done in two stages :
# 1) After loading the data with FRELLED in the usual way, run this script. This reduces the file only to the essential 
# elements and writes a text file to enable correct import into Blender 2.91.
# 2) Open the FRELLED_VR_291.blend file using Blender 2.91 and run the import script contained therein. This will append the 
# contents of this .blend file (you specify it in the script) in such a way as to enable virtual reality rendering.

# The only parameter the user can set in this script is the name of the text file to produce. The second script has more 
# parameters so you should read that section before running it.

# Standalone script not called by any of the others. Must be run manually.

import bpy
import os
import numpy


# *** USER CAN ALTER THIS BUT NOTHING ELSE ***
outputfile = open('FRELLEDExportFile.txt','w')


# Disable the modal views script so we can alter layers and suchlike
bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False

print('Moving the objects to the correct layer and unparenting...')

# Make all VISIBLE objects selectable
for ob in bpy.data.objects:
	if ob.hide == False:
		ob.hide_select = False

# Deselect everything on all layers in the 3D scene (no point in doing this in 2D mode)
bpy.data.scenes['3D'].layers = [True]*20
bpy.ops.object.select_all(action='DESELECT')

# Select all objects on layers 1, 2 and 3 (the visible images of all three projections; excess objects are hidden so will not 
# yet be selected)
for ob in bpy.data.objects:
	if ob.layers[0] == True and ('True' not in ob.layers[1:20]):
		ob.select = True
		
	if ob.layers[1] == True and (ob.layers[0] == False and 'True' not in ob.layers[2:20]):
		ob.select = True
		
	if ob.layers[2] == True and (ob.layers[0] == False and ob.layers[1] == False and 'True' not in ob.layers[3:20]):
		ob.select = True
		
	# And also keep layer 5, the axes
	if ob.layers[4] == True and ('True' not in ob.layers[0:3] and 'True' not in ob.layers[5:20]):
		ob.select = True
	
	
# Go through the selection and move them all to layer 6
for ob in bpy.context.selected_objects:
	oblayers = [False]*20
	oblayers[5] = True
	ob.layers = oblayers

	# Unparent the selection whilst applying the transform
	#bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
	
	# Same but without using bpy.ops (avoids context errors)
	# https://blender.stackexchange.com/questions/9200/how-to-make-object-a-a-parent-of-object-b-via-blenders-python-api
	parented_wm = ob.matrix_world.copy()
	ob.parent = None
	ob.matrix_world = parented_wm
	
bpy.context.scene.update()


print('Removing unused objects...')

# Unhide all objects
for ob in bpy.data.objects:
	ob.hide = False
	
# Make all objects selectable (the ones we unhid are still not
# selectable yet)
for ob in bpy.data.objects:
	ob.hide_select = False

# Invert the object selection, i.e. get the objects we don't need
bpy.ops.object.select_all(action='INVERT')
# Delete all the selected objects
bpy.ops.object.delete()

# Alternative method to remove all unselected objects
#obs = bpy.data.objects
#for ob in obs:
#	if ob.select == False:
#		obs.remove(obs[ob.name], do_unlink=True)

# Set the visible layer to 6, just because it looks nicer
viewlayers = [False]*20
viewlayers[5] = True
bpy.data.scenes['3D'].layers = viewlayers


# Add an empty we'll use for scaling the images in 2.91. Place it at the centre of the outline object and make it the same 
# size as the 0th XY plane (should always exist, especially in VR !)
scalingemp = bpy.data.objects.new('ScalingEmpty', None )
bpy.context.scene.objects.link(scalingemp)
scalingemp.location[0] = bpy.data.objects['3DWholeCubeAxes_Outline'].location[0]
scalingemp.location[1] = bpy.data.objects['3DWholeCubeAxes_Outline'].location[1]
scalingemp.location[2] = bpy.data.objects['3DWholeCubeAxes_Outline'].location[2]

imgsize = bpy.data.objects['Image_XY_3D_000'].scale[0]
scalingemp.scale[0] = imgsize
scalingemp.scale[1] = imgsize
scalingemp.scale[2] = imgsize

# Update the scene so the scales are correct. Have to do this BEFORE parenting otherwise it will only update afterwards, so 
# the scaling transform of the empty will be applied to the child images, which we don't want !
bpy.context.scene.update()

# First, parent only the XY images to the empty, without applying any transform
for ob in bpy.data.objects:
	if 'XY' in ob.name:
		ob.parent= scalingemp
		ob.matrix_parent_inverse = scalingemp.matrix_world.inverted()

bpy.context.scene.update()

# Now we rotate the empty. This is because the way FRELLED scales the images is not the same as if they're loaded to the 
# default coordinates that we'll use in 2.9
scalingemp.rotation_euler[0] = numpy.radians(0.0) 
scalingemp.rotation_euler[1] = numpy.radians(-180.0) 
scalingemp.rotation_euler[2] = numpy.radians(-180.0) 

bpy.context.scene.update()

# Now we parent all the other objects to the empty, again ensuring that the transform is not applied (don't parent the empty 
# itself, Blender will throw a wobbly !)
for ob in bpy.data.objects:
	if ob.parent == None and ob != scalingemp:
		ob.parent = scalingemp
		ob.matrix_parent_inverse = scalingemp.matrix_world.inverted()

bpy.context.scene.update()


print('Writing text file for import into Blender 2.91...')

# Write names of objects with materials and textures to a file. This can be used in Blender 2.91 for creating Eeevee-friendly 
# materials.
outputfile.write('#Object	Material	Image'+'\n')

# Just in case any "deleted" objects are still in memory, select all the objects (which automatically restricts to those which
# are in the scene and visible)
bpy.ops.object.select_all()

for ob in bpy.context.selected_objects:
	# Check if object is a mesh (not much chance of them being anything else at this stage, but you never know)
	if ob.type == 'MESH':
		# Check if object has any materials
		if len(ob.data.materials) > 0:
			# Make sure it's the first material slot
			if ob.data.materials[0] != None:
				mat = ob.data.materials[0]
				# Check that material has a texture in the first slot
				if mat.texture_slots[0] != [] and mat.texture_slots[0] != None:
					tex = mat.texture_slots[0].texture
					
					#print(ob.name,mat.name,tex.name)
					
					imagename = tex.image.name
						
					# Now we can write everything to the file
					outputfile.write(str(ob.name)+', '+str(mat.name)+', '+str(imagename)+'\n')

outputfile.close()

# Deselect everything
bpy.ops.object.select_all(action='DESELECT')

print('Done !')					