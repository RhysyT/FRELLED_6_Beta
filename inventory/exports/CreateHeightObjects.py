# Create the basic heightfield object with the correct number of vertices, but does no displacement. Also assigns the material

# Script imported as function(s) in FRELLEDGUI.py; EnabledHeights.py

import bpy
import numpy
import imp

# Internal script imported as a function
import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

   
def createheightobs(proj, sizex, sizey, sizez):
    heightobname = 'Image_'+proj+'_2D_000_heightfield'
    
    print('Creating heightfield mesh for',proj,'...')
    
    # Get the stretch factor
    stretchfac = getstretch('onlystretch')
    
    # Check that the vertex count would be acceptable, and set the number of subdivisions for the grid
    maxverts = 1E6
    if proj == 'XY':
        meshverts = sizex*sizey
        xsubdiv = sizex
        ysubdiv = sizey      
    if proj == 'XZ':
        meshverts = sizex*sizez
        xsubdiv = sizex
        ysubdiv = sizez 
    if proj == 'ZY':
        meshverts = sizex*sizey
        xsubdiv = sizez
        ysubdiv = sizey 
    
    if meshverts > maxverts:
        print('Sorry, heightfield mesh requires too many vertices !')
        popup('Sorry, data too large to display at a heightfield !', "Data too large !")
        
        
    if meshverts <= maxverts:
        bpy.ops.mesh.primitive_grid_add(x_subdivisions = xsubdiv, y_subdivisions = ysubdiv)
	
    	# Rename it
        heightfieldob = bpy.context.selected_objects[0]
        heightfieldob.name = heightobname
        
        # Position in at the centre of the cube (bpy.ops places it at cursor position)
        heightfieldob.location[0] = sizex/2.0
        heightfieldob.location[2] = sizey/2.0
        heightfieldob.location[1] = (sizez/2.0)*stretchfac
    	
    	# Give it the same scaling as rotation as the source plane. This will allow us to use the global vertex coordinates as
        # pixel positions. Also set layers
    	# Default scaling is 1.0, diameter = 2.0
        oblayers = [False]*20        
        if proj == 'XY':
            heightfieldob.scale[0] = sizex/2.0
            heightfieldob.scale[1] = sizey/2.0
            heightfieldob.rotation_euler[0] = numpy.radians(90.0)
            
            # Toggle edit mode for wireframe display
            bpy.context.scene.objects.active = heightfieldob
            bpy.ops.object.editmode_toggle()
            bpy.context.scene.update()
            bpy.ops.object.editmode_toggle()
            bpy.context.scene.update()
            
            oblayers[0] = True
            heightfieldob.layers = oblayers

        if proj == 'XZ':
            heightfieldob.scale[0] = sizex/2.0
            heightfieldob.scale[1] = sizez/2.0 * stretchfac
            # No need to set rotation in this case, defaults are correct
            
            # Toggle edit mode for wireframe display
            bpy.context.scene.objects.active = heightfieldob
            bpy.ops.object.editmode_toggle()
            bpy.context.scene.update()
            bpy.ops.object.editmode_toggle()
            bpy.context.scene.update()
            
            oblayers[1] = True
            heightfieldob.layers = oblayers
           
        if proj == 'ZY':
            heightfieldob.scale[0] = sizey/2.0 
            heightfieldob.scale[1] = sizez/2.0 * stretchfac      
            heightfieldob.rotation_euler[1] = numpy.radians(-90.0) 
            # For this projection we also have to flip normals, otherwise the desired direction of displacement gives an ugly
            # shading appearance
            bpy.context.scene.objects.active = heightfieldob
            bpy.ops.object.editmode_toggle()
            bpy.context.scene.update()
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.mesh.flip_normals()
            bpy.ops.object.editmode_toggle()
            bpy.context.scene.update()
            
            oblayers[2] = True
            heightfieldob.layers = oblayers

                   
        # Get the material from the source plane
        sourceplane = bpy.data.objects['Image_'+proj+'_2D_000']
        sourcemat = sourceplane.material_slots[0].material
       
        # Since the new object will not have any material slots active, append the material to it
        heightfieldob.data.materials.append(sourcemat)