# Deletes the selected regions and all their associated maps. Very similar to KillSelectedsObjectButton.py, just with a
# slightly different structure. Creates all the lists first rather than deleting everything one at a time. Also contains some
# old code (for posterity's sake) of the alternative method of renamining and unlinking objects, a much less effective method
# of removal !

# Script executed by : FRELLEDAnalysis.py

import bpy

regprefix = bpy.data.scenes['Blender Data'].analysis_props.region_prefix
obs = bpy.context.selected_objects

# OBSOLETE CODE. Now using the remove function, not necessary to do unlinking !
## Want to ensure objects are removed from both scenes
#currentscname = bpy.context.scene.name
#currentscene = bpy.data.scenes[currentscname]
#if currentscname == '2D':
#    otherscene = bpy.data.scenes['3D']
#if currentscname == '3D':
#    otherscene = bpy.data.scenes['2D']
    
# Lists of objects, materials and textures to delete
objectstodelete = []
matlist = []
texlist = []

# Get a list of the selected regions    
reglist = selectedregions()

# Create lists of all the objects, materials and textures we want to delete
for thisreg in reglist:
    
    regprefix = thisreg.name.split('_Region')[0]
    
    for ob in bpy.data.objects:
        if regprefix in ob.name:
            objectstodelete.append(ob)
            
            # Not all region-associated objects have materials/textures, e.g. cameras. Safer to wrap this search in try-except
            # since all they do is add to lists. No harm if anything not added.
            try:
                for mat in ob.data.materials:                            
                    if mat is not None:
                        matlist.append(mat)
                
                        for slot_n in range(len(mat.texture_slots)):
                            # Get the textures from all non-empty texture slots
                            if mat.texture_slots[slot_n] is not None:
                                tex = mat.texture_slots[slot_n].texture
                                texlist.append(tex)
            except:
                pass   

        
# We can use the "remove" function to remove the textures, but this can only apply to Blender collections, not regular Python 
# lists. Therefore we have to go through all textures in the scene (file ?), but only removing those in our list
texs = bpy.data.textures    
        
for tex in texlist:
    texs.remove(tex,do_unlink=True)
            
# Now we repeat the process for the materials. Again we operate on the whole collection of materials, but only remove those in 
# our list
mats = bpy.data.materials
    
for mat in matlist:
    # Special exception : don't remove the axes material. This is used for the main axes as well as those of the whole cube
    # regions, so if we deleted this, the main axes would turn black
    if mat.name != 'AxesSolid':
        mats.remove(mat,do_unlink=True)
        
# Finally we do the same for the objects
obs = bpy.data.objects

for ob in objectstodelete:
    obs.remove(ob,do_unlink=True) 

# Update the scene to refresh the display
bpy.context.scene.update()

# OLD CODE. Renames and unlinks objects, but this is not as robust as properly removing them !            
#    for ob in objectstodelete:
#        ob.name = '*****'
#        try:
#            currentscene.objects.unlink(ob)
#        except:
#            pass
#        try:
#            otherscene.objects.unlink(ob)
#        except:
#            pass
#        otherscene.update()