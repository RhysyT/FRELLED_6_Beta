# DO NOT USE. This script has been replaced by a safer, faster, simpler version. Use 'ConvertIsosToVR.py' instead ! This
# script is preserved only for archival purposes.

# Script for setting up the file for virtual reality conversion in Blender 2.91.
# WARNING : THIS SCRIPT WILL MAKE CRITICAL ALTERATIONS TO THE .BLEND FILE. DO NOT RUN ON FILES BEING USED FOR ANALYSIS !
# Better to first save the file with a new name and then run the script !

# This is a modification of the "ConvertToVR.py" script that works on images. This version is desgined for the simpler case of
# isosurfaces. All it does is delete everything in the file except the isosurfaces, which it moves to layer 6 and parents 
# together. It also outputs the basic material properties (the import script in 2.91 will use different materials for
# rendering and display, since Blender's internal engine was removed and the realtime display is different)

# Standalone script not called by any of the others. Must be run manually.

import bpy
import os
import numpy


# *** USER CAN ALTER THIS BUT NOTHING ELSE ***
outputfile = open('FRELLEDExportFile.txt','w')

# Go through each material and store its name and diffuse colour components
for mat in bpy.data.materials:
    if 'isosurf' in mat.name:
        outputfile.write(mat.name+' '+mat.diffuse_color[0]+' '+mat.diffuse_color[1]+' '+mat.diffuse_color[2]+'\n')
        
outputfile.close()    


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

# Select all isosurfaces
for ob in bpy.data.objects:
	if 'isosurf' in ob.name:
		ob.select = True

# Select everything on the axes layer
for ob in bpy.data.objects:
	if ob.layers[4] == True:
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
	
# Make all objects selectable (the ones we unhid are still not selectable yet)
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

cubesize = bpy.data.objects['3DWholeCubeAxes_Outline'].scale[0]
scalingemp.scale[0] = cubesize
scalingemp.scale[1] = cubesize
scalingemp.scale[2] = cubesize

# Update the scene so the scales are correct. Have to do this BEFORE parenting otherwise it will only update afterwards, so 
# the scaling transform of the empty will be applied to the child images, which we don't want !
bpy.context.scene.update()

# Parent the isosurfaces to the empty
for ob in bpy.data.objects:
	if 'ScalingEmpty' not in ob.name
		ob.parent= scalingemp
		ob.matrix_parent_inverse = scalingemp.matrix_world.inverted()

bpy.context.scene.update()

# Deselect everything
bpy.ops.object.select_all(action='DESELECT')

print('Done !')					