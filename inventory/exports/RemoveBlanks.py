# Remove blank template planes, materials and textures so they can be re-created.
# This script is only needed in 3D mode since there will only be a single image in 2D mode, which never needs to be removed -
# the texture update is handled elsewhere anyway.

# Script executed by : FRELLEDDeveloper.py; LoadDataButton.py

import bpy

print('Removing all image planes, together with their materials and textures. Warning, this may be slow !')

# Try and remove all projections
projlist = ['XY','XZ','ZY']

# First the textures :
print('Removing textures..')
texs = bpy.data.textures
for tex in texs:
    for proj in projlist:
        # Necessary to wrap this in try...except since it checks the current texture for each entry in projlist. As soon as 
        # it's been removed, the "tex" object no longer exists
        try:
            if 'Image_'+proj+'_3D' in tex.name:
                texs.remove(tex,do_unlink=True)
        except:
            pass
        
print('Textures cleared !')
    
# Next the materials :
print('Removing materials...')
mats = bpy.data.materials
for mat in mats:
    for proj in projlist:
        try:
            if 'Image_'+proj+'_3D' in mat.name:
                mats.remove(mat,do_unlink=True)
        except:
            pass
        
print('Materials cleared !')
    
# Finally the objects
print('Removing objects...')
obs = bpy.data.objects
for ob in obs:
    for proj in projlist:
        try:
            if 'Image_'+proj+'_3D' in ob.name:
                obs.remove(ob,do_unlink=True)
        except:
            pass
        
print('Objects cleared !')
print()
print('NOTE : To ensure everything is fully deleted from the file, save it, close it and re-open. Sometimes Blender keeps things in memory even when supposedly unlinked from all scenes. It may be necessary to do this several times.')