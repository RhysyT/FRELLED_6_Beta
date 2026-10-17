# Script for setting up the file for virtual reality conversion in Blender 2.91.
# Simpler non-invasive version of the original isosurface conversion script. All this does is list the objects and materials
# in a text file, plus the coordinates of the centre of the data. All the rest is then done by a script in the Blender 2.91 
# file.
# The old script is still present for archive purposes ("ConvertIsosToVR_OLD.py") but there really isn't much point in it at
# all.
# It might still be worth altering this script slightly to include size of the outline object. This will guarantee the scaling
# is accurate when imported into Blender 2.91.

# Standalone script not called by any of the others. Must be run manually.

# TO USE : 
# 1) Generate the isosurfaces you want to view in VR.
# 2) Save this file !
# 3) Make any alterations to the output file (below) then run this script.
# 4) Copy the "VR_Isosurface_Import_2.91.blend" file from the "ExtraScripts" subdirectory into the same location as this file.
# Open this in any Blender version from 2.91-4.0 inclusive (will probably work in earlier and later versions too). See the 
# instructions in that file for how to proceed.

import bpy
import os
import numpy

print('Producing VR export file...')

# *** USER CAN ALTER THIS BUT NOTHING ELSE ***
outputfile = open('FRELLEDIsoExportFile.txt','w')

# First write the location of the centre of the data
outlineob = bpy.data.objects['3DWholeCubeAxes_Outline']
outputfile.write('LOCATION = '+str(outlineob.location[0])+' '+str(outlineob.location[1])+' '+str(outlineob.location[2])+'\n')

# Now go through each object. If it's isosurface, write the name of the object, its material, and its material RGB values
for ob in bpy.data.objects:
	if 'isosurf' in ob.name:
		mat = ob.material_slots[0].material
		outputfile.write(ob.name+' '+mat.name+' '+str(mat.diffuse_color[0])+' '+str(mat.diffuse_color[1])+' '+str(mat.diffuse_color[2])+'\n')
        
outputfile.close()    

print('Done !')	
		