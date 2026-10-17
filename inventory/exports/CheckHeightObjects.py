# Check that heightfield objects exist, have the correct number of dimensions, and the correct number of vertices

# Script imported as function(s) in FRELLEDGUI.py; EnabledHeights.py

import bpy

def checkheightobs(proj, sizex, sizey, sizez):
    # Simplify syntax
    CP = bpy.data.scenes['Blender Data'].custom_props
    
    heightobname = 'Image_'+proj+'_2D_000_heightfield'
    
    if bpy.data.objects.get(heightobname) is None:
        print('Heightfield for',proj,'projection not found !')
        return False
    
    if bpy.data.objects.get(heightobname) is not None:
        heightob = bpy.data.objects.get(heightobname)
        nverts = len(heightob.data.vertices[:])
        
        # Need to compare with the number of vertices we're expecting
        if proj == 'XY':
            nverts_expected = sizex*sizey        
        if proj == 'XZ':
            nverts_expected = sizex*sizez
        if proj == 'ZY':
            nverts_expected = sizez*sizey
            
        if nverts != nverts_expected:
            print('Expected',nverts_expected,'found',nverts,'!')
            print('Deleting object...')
            heightob.name = '*****'
            try:
                bpy.data.scenes['2D'].objects.unlink(ob)
            except:
                pass               
            return False
        
        if nverts == nverts_expected:
            # If we're activiating heightfields, then ensure the heightfield is visible
            if CP.use_heightfields == True:
                heightob.hide = False
                heightob.hide_render = False
            # If decactiviating heightfields, hide the heightfield
            if CP.use_heightfields == False:
                heightob.hide = True
                heightob.hide_render = True
            
            return True