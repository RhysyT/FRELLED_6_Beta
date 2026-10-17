# Completely deletes the selected objects, including all their associated materials and textures, regardless of whether they
# have multiple users or not

# Script executed by : FRELLEDDeveloper.py

import bpy

for ob in bpy.context.selected_objects:
    # Store the materials used in this object in a list
    matlist = []
    
    for mat in ob.data.materials:
        # Store the textures used in this material in a list
        texlist = []                
        
        if mat is not None:
            matlist.append(mat)
        
            for slot_n in range(len(mat.texture_slots)):
                # Get the textures from all non-empty texture slots
                if mat.texture_slots[slot_n] is not None:
                    tex = mat.texture_slots[slot_n].texture
                    texlist.append(tex)
        
        # We can use the "remove" operator to remove the textures, but this can only apply to Blender collections, not regular
        # Python lists. Therefore we have to go through all textures in the scene (file ?), but only removing those in our list
        texs = bpy.data.textures    
        
        for tex in texlist:
            texs.remove(tex,do_unlink=True)
            
    # Now we repeat the process for the materials. Again we operate on the whole collection of materials, but only remove those
    # in our list
    mats = bpy.data.materials
    
    for mat in matlist:
        mats.remove(mat,do_unlink=True)
        
# Finally we do the same for the objects
oblist = bpy.context.selected_objects
obs = bpy.data.objects

for ob in oblist:
    obs.remove(ob,do_unlink=True) 