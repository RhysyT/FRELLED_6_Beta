# Creates an image plane with a single image texture
# Requires a region object as input, the type of mapping that will be applied (in order to set the names correctly), and the 
# image to be used in the texture

# Script imported as function(s) in FRELLEDAnalysis.py; GenerateRegionMapButton.py

import bpy
import imp
import math
import numpy

# Internal script imported as function
import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

def createmapobject(region, maptype, img):
    # Set the name, visible layer, and z position offset to prevent objects overlapping with each other
    if maptype == 'flux':
        mapsuffix = '_FluxMap'
        maplayer = 5
        offset = 1
    if maptype == 'velocity':
        mapsuffix = '_VelocityMap'
        maplayer = 8
        offset = 2
    if maptype == 'disp':
        mapsuffix = '_VelDispMap'
        maplayer = 13
        offset = 3
    if maptype == 'sdss':
        mapsuffix = '_RGB' 
        maplayer = 14
        offset = 4  
    if maptype == 'pflux':
        mapsuffix = '_PeakFluxMap'
        maplayer = 5
        offset = 5                
    
    # Set the map layer to be visible. If we don't do this, scaling and other object parameters will be incorrect.
    scn = bpy.context.scene
    scnlayers = scn.layers
    scnlayers[maplayer] = True         # Display the axes layer
    scn.layers = scnlayers
    
    
    # Get the region coordinates    
    ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(region)
    
    mapname = region.name.split('_Region')[0]+mapsuffix
    
    # Create the material :
    mat = bpy.data.materials.new(name=mapname)
    mat.use_shadeless = True
    mat.diffuse_color = [1.0,1.0,1.0]
    mat.use_transparency = True
    # We can set transparency method with e.g. mat.transparency_method = 'Z_TRANSPARENCY' but the default is fine here
    # The MakeMap_Transparency.py alters the transparency settings after generating each map anyway, so doesn't really matter
    # if the settings here are correct
                        
    # Give it an image texture
    maptex = bpy.data.textures.new(mapname, 'IMAGE')
    maptex.use_mipmap = False
    maptex.use_interpolation = False
    maptex.filter_type = 'BOX'
    maptex.filter_size = 0.1

    # Add the texture to the material slot (or maybe use the append method instead ?)
    # "maptex" is the texture itself. "mattex" is how that texture is applied to the material.
    mat.texture_slots.add()
    mattex = mat.texture_slots[0]
    mattex.texture = maptex
            
    # Set how the texture is applied and what it does
    mattex.texture_coords = 'ORCO'
    # We could also set use_map_colour_diffuse but it's on by default, no need to set
    mattex.blend_type = 'MULTIPLY'
    mattex.scale[1] = -1    # PIL images are upside-down
                        
    # Load the image - we already have it in Blender internal image format, don't need to get the file itself
    #imfilename = blenddir+'/SDSS/'+str(imname)
    #img = bpy.data.images.load(imfilename)
    maptex.image = img
    
    # Set the brightness to 1.1 (gives much better render results) :
    maptex.intensity = 1.1
    # Would be better to do this in PIL on the image itself... preserve the original image and use a modified copy for display,
    # so could do this interactively...
                        
    # Now create the object and give it the material we just created
    bpy.ops.mesh.primitive_plane_add()
    mapob = bpy.context.selected_objects[0]
        
    mapob.name = mapname
                        
    # Linking the object to scene not necessary - will appear on the current scene by default, and we don't want it to be on 
    # the other scene automatically
    
    # Set layers 
    mapoblayers = [False]*20
    mapoblayers[maplayer] = True
    mapob.layers = mapoblayers
                        
    # Set scale and location
    # For SDSS, image resolution is (almost certainly) much higher than the available data. In this case we can simply scale 
    # the map to the original region
    if maptype == 'sdss':
        mapob.location[0] = ox
        mapob.location[1] = oy + (wy/2.0) + offset
        mapob.location[2] = oz
            
        mapob.scale[0] = osx / 2.0
        mapob.scale[1] = -(osz / 2.0)   # Vertically flipped. Not sure why necessary but it is
        mapob.scale[2] = osy / 2.0
    
    # But for data constructed from the FITS file, we have to extract integer-sized regions. This means we'll have to adjust 
    # the XY size and position so it spans the correct integer pixels, thus it will be slightly smaller than the region
    if 'sdss' not in maptype :
        # These are necessarily the same criteria used for extracting the map itself, but as in that case, we need to round UP
        # for the minimum pixel value and DOWN for the maximum
        mapminx = math.ceil(ox - (osx/2.0))
        mapmaxx = int(ox + (osx/2.0))
        mapminy = math.ceil(oz - (osz/2.0))
        mapmaxy = int(oz + (osz/2.0))
    
        # We only need to round to integers when computing the edges of the map - we can use floats for the object size and 
        # position
        maplocx = (mapmaxx + mapminx) / 2.0
        maplocy = (mapmaxy + mapminy) / 2.0
        mapszex = mapmaxx - mapminx
        mapszey = mapmaxy - mapminy
        
        mapob.location[0] = maplocx
        mapob.location[1] = oy + (wy/2.0) + offset  # Same as for SDSS
        mapob.location[2] = maplocy
        
        mapob.scale[0] = mapszex / 2.0
        mapob.scale[1] = mapszey / 2.0 
        mapob.scale[2] = mapszey / 2.0
             
    # Rotate to correct orientation
    mapob.rotation_euler[0] = numpy.radians(90.0)         
                        
    # Assing the material
    mapob.data.materials.append(mat)