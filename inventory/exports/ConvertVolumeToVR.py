# Script for setting up the file for virtual reality conversion in Blender 2.91.
# Simpler non-invasive version of the original volumetric conversion script. All this does is list the objects and materials
# in a text file, plus the coordinates of the centre of the data. All the rest is then done by a script in the Blender 2.91 
# file.

# Standalone script not called by any of the others. Must be run manually.

# TO USE : 
# 1) Load the volumetric data you want to view in VR.
# 2) Save this file !
# 3) Make any alterations to the output file (below) then run this script.
# 4) Copy the "VR_Volume_Import_2.91.blend" file from the "ExtraScripts" subdirectory into the same location as this file.
# Open this in any Blender version from 2.91-4.0 inclusive (will probably work in earlier and later versions too). See the 
# instructions in that file for how to proceed.

import bpy
import os
import numpy

print('Producing VR export file...')

# *** USER CAN ALTER THIS BUT NOTHING ELSE ***
outputfile = open('FRELLEDVolumetricExportFile.txt','w')

# First write the location of the centre of the data
outlineob = bpy.data.objects['3DWholeCubeAxes_Outline']
outputfile.write('LOCATION = '+str(outlineob.location[0])+' '+str(outlineob.location[1])+' '+str(outlineob.location[2])+'\n')

# Now go through each object. If it's an image plane, write the name of the object, its material, its material RGB values and
# alpha, and the full path to the image texture
for ob in bpy.data.objects:
    # Select only visible image planes. This will include the reverse angle images; could add in a check for "rev" to exclude 
    # if necessary
    if 'Image' in ob.name and ob.hide == False:	
        mat = ob.material_slots[0].material
        tex = bpy.data.textures.get(ob.name)
        if tex is not None:
            imagepath = tex.image.filepath
            # Since the file path may contain spaces, insert commas rather than spaces between each variable
            outputfile.write(str(ob.name)+','+str(mat.name)+','+str(mat.diffuse_color[0])+','+str(mat.diffuse_color[1])+','+str(mat.diffuse_color[2])+','+str(mat.alpha)+','+str(imagepath)+'\n')
        
# We don't need to specify the parent empties because these will always have the same names, and there's no harm in appending
# empties which aren't used, so the import script will just append all three of them.
    
outputfile.close()    

print('Done !')