# Adjust the texture effects

# Script executed by : FRELLEDGUI.py; LoadDataButton.py

import bpy

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props

# Iterate over all objects set to be visible
for ob in bpy.data.objects:
    # Special case of a single isosurface level : set just the colour and alpha
    if '_isosurf_' in ob.name and '_ONELEVEL' in ob.name:
        # Get material data from object (can't rely on having the same name as the object, as for the case of image planes
        # below)
        mat = ob.material_slots[0].material
        mat.alpha = CP.alpha
        mat.diffuse_color = CP.base_colour
        

    # Main section - alter the FITS data display, including colour, alpha, and blending modes
    if 'Image' in ob.name and '_rev' not in ob.name and ob.hide == False:
        # Heightfield object uniquely has a trailing _heightfield in its name, must trim this to get the material name (if not
        # present in the name, the split won't affect the name at all so this works for the rest of the image planes too)
        mat = bpy.data.materials[ob.name.split('_heightfield')[0]]
        
        # Set some base material properties
        mat.alpha = CP.alpha
        mat.diffuse_color = CP.base_colour
        
                
        # PRIMARY FILE
        if CP.maincolourmode == CP.mainalphamode:
            # Disable the duplicate texture (first is always enabled)
            mat.use_textures[1] = False
            # Set the blending type
            mat.texture_slots[0].blend_type = CP.maincolourmode
            # Let the texture affect both colour and alpha
            mat.texture_slots[0].use_map_alpha = True 
            mat.texture_slots[0].use_map_color_diffuse = True
            # Set the colour and transparency factors
            mat.texture_slots[0].diffuse_color_factor = CP.primecolr
            mat.texture_slots[0].alpha_factor = CP.primealph
            
        # 2) User wants different blending types for colour and alpha
        if CP.maincolourmode != CP.mainalphamode:
            # Enable the duplicate texture
            mat.use_textures[1] = True
            
            # Set the blending modes
            mat.texture_slots[0].blend_type = CP.mainalphamode
            mat.texture_slots[1].blend_type = CP.maincolourmode
            
            # Let the first texture affect only the alpha
            mat.texture_slots[0].use_map_alpha = True 
            mat.texture_slots[0].use_map_color_diffuse = False
            mat.texture_slots[0].alpha_factor = CP.primealph
            
            # Let the duplicate texture affect only the colour
            mat.texture_slots[1].use_map_alpha = False 
            mat.texture_slots[1].use_map_color_diffuse = True                 
            mat.texture_slots[1].diffuse_color_factor = CP.primecolr
            
        # SECONDARY FILE
        # If we're not using multi-volume mode at all, or using Colour mode, turn off the second images
        if CP.multi_component == False or (CP.multi_component == True and CP.multivol_mode == 'Colour'):
            mat.use_textures[2] = False
            mat.use_textures[3] = False

        # If we're using true multi-volume mode, proceed in the same way as for the primary file but on the second set of
        # textures
        if CP.multi_component == True and CP.multivol_mode == 'Volume':
            # 1) User wants the same blending type for colour and alpha
            if CP.secondcolourmode == CP.secondalphamode:
                # Enable the main and disable the duplicate texture 
                mat.use_textures[2] = True
                mat.use_textures[3] = False
                # Set the blending type
                mat.texture_slots[2].blend_type = CP.secondcolourmode
                # Let the texture affect both colour and alpha
                mat.texture_slots[2].use_map_alpha = True 
                mat.texture_slots[2].use_map_color_diffuse = True
                # Set the colour and transparency factors
                mat.texture_slots[2].diffuse_color_factor = CP.secndcolr
                mat.texture_slots[2].alpha_factor = CP.secndalph
            
            # 2) User wants different blending types for colour and alpha
            if CP.secondcolourmode != CP.secondalphamode:
                # Enable both textures
                mat.use_textures[2] = True
                mat.use_textures[3] = True
                
                # Set the blending modes
                mat.texture_slots[2].blend_type = CP.secondalphamode
                mat.texture_slots[3].blend_type = CP.secondcolourmode
                
                # Let the first texture affect only the alpha
                mat.texture_slots[2].use_map_alpha = True 
                mat.texture_slots[2].use_map_color_diffuse = False
                mat.texture_slots[2].alpha_factor = CP.secndalph
                
                # Let the duplicate texture affect only the colour
                mat.texture_slots[3].use_map_alpha = False 
                mat.texture_slots[3].use_map_color_diffuse = True                 
                mat.texture_slots[3].diffuse_color_factor = CP.secndcolr
                                
        # IF VELOCITY MAPS USED, DISABLE COLOUR CONTRIBUTION FROM ALL FITS TEXTURES IN 3D MODE
        if CP.velocity_map == True and CP.viewmode == '3D':
            mat.texture_slots[0].use_map_color_diffuse = False
            mat.texture_slots[1].use_map_color_diffuse = False
            mat.texture_slots[2].use_map_color_diffuse = False
            mat.texture_slots[3].use_map_color_diffuse = False
            mat.texture_slots[4].use_map_color_diffuse = True
        
        # In 2D mode we need to ensure the velocity map is contributing colour. This is because the 2D material doesn't use
        # alpha so we have to use colour. Also in both modes (below) this contribution is disabled if velocity maps are not 
        # used so we have to enforce it here, otherwise we can toggle maps on and off only once !    
        if CP.velocity_map == True and CP.viewmode == '2D':
            mat.texture_slots[4].use_map_color_diffuse = True
            
        # If not used, texture settings for other maps are already correct, so just disable the velocity map contribution
        # itself (both modes)
        if CP.velocity_map == False:
            mat.texture_slots[4].use_map_color_diffuse = False
    
bpy.context.scene.update()