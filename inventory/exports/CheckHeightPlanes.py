# Check heightfield source planes exist, return those that do (and have image data loaded) as a list. Also sets whether the
# source plane should be visible and sets it to be shadeless or shaded

# Script imported as function(s) in FRELLEDGUI.py

import bpy

def checkheightsource():
    # Simplify syntax
    CP = bpy.data.scenes['Blender Data'].custom_props
    
    sourceplanes = []
    
    # Check the source planes exist (they surely do, this is just a sanity check)
    for proj in ['XY', 'XZ', 'ZY']:
        sourcedobname = 'Image_'+proj+'_2D_000'
        sourceob = bpy.data.objects.get(sourcedobname)
        
        # More importantly, check they have data loaded which we can display
        if sourceob is not None: 
            #sourcemat = sourceob.material_slots[0].material
            maintex = bpy.data.textures[sourcedobname]
            currentimage = maintex.image
            if currentimage != None:
                sourceplanes.append(proj)
                
            # If we're activating heightfields, then hide the source plane and make the material shaded
            if CP.use_heightfields == True:
                sourceob.hide = True
                sourceob.hide_render = True
                bpy.data.materials[sourcedobname].use_shadeless = False
            # If decactivating heightfields, then reveal the source plane and make the material shadeless
            if CP.use_heightfields == False:
                sourceob.hide = False
                sourceob.hide_render = False    
                bpy.data.materials[sourcedobname].use_shadeless = True            
                                
    return sourceplanes