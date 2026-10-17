# Remove all user-created stuff (regions, cameras etc.), leaving the basics intact

# Script executed by : FRELLEDDeveloper.py

import bpy

if bpy.data.scenes['Blender Data'].develop_props.remothers == True:
    print('Removing objects...')
    # Store the objects we want to delete in a list
    oblist = []
    
    for ob in bpy.data.objects:
        # Store the materials used in this object in a list
        matlist = []
        
        # Only proceed if the object is NOT one of the defaults. The list check is fine if there are exact matches; note also
        # at the end the check is done the other way around to see if the object name contains the "Image_" or "WholeCubeAxes"
        # strings anywhere
        if ob.name not in ['2DUseXY', '2DUseXZ', '2DUseZY', '2DXYEmpty', '2DXZEmpty', '2DZYEmpty', '3DUseXY', '3DUseXZ', '3DUseZY', '3DXYEmpty', '3DXZEmpty', '3DZYEmpty', 'Master_MainEmpty', 'Master_RotEmpty', 'MasterCamera', 'SpecialCubes'] and ('Image_' not in ob.name) and ('WholeCubeAxes' not in ob.name):
            print('Removing object :',ob.name)
            oblist.append(ob)
            
            # Only try and compile material/textures list if the object is a mesh, since other objects can't have materials
            if ob.type == 'MESH':        
                for mat in ob.data.materials:
                    # Store the textures used in this material in a list
                    texlist = []                
                    
                    # Avoid removing the axes materials - these are used by user-created regions but exist independently
                    if mat is not None and mat.name not in ['AxesSolid', 'AxesWire']:
                        matlist.append(mat)
                    
                        for slot_n in range(len(mat.texture_slots)):
                            # Get the textures from all non-empty texture slots
                            if mat.texture_slots[slot_n] is not None:
                                tex = mat.texture_slots[slot_n].texture
                                texlist.append(tex)
                    
                    # We can use a special "remove" operator to remove the textures, but this can only apply to Blender 
                    # collections, not regular Python lists. Therefore we have to go through all textures in the scene, but 
                    # only removing those in our list
                    texs = bpy.data.textures    
                    
                    for tex in texlist:
                        # Can't remove None type textures. Not sure why these sometimes exist, but they do
                        if tex is not None:
                            texs.remove(tex,do_unlink=True)
                    
            # Now we repeat the process for the materials. Again we operate on the whole collection of materials, but only
            # remove those in our list
            mats = bpy.data.materials
            
            # Doesn't seem to be any need to check that materials are not None
            for mat in matlist:
                mats.remove(mat,do_unlink=True)
                
    # Finally we do the same for the objects
    obs = bpy.data.objects
        
    for ob in oblist:
        obs.remove(ob,do_unlink=True) 

print('Objects removed !')

if bpy.data.scenes['Blender Data'].develop_props.remothers == False:
    popup('The "Others" toggle must be enabled to remove the other file components !', 'Safety warning !')
    print('Safety first ! You need to enabled the "Others" toggle button to remove the non-FITS components from the file.')
