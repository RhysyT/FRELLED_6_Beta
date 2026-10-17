# Script to import FRELLED volumetrics in an EEVEE-friendly way for VR. User supplies the
# .blend file and the FRELLED-generated text file containg a list of objects and materials.

# This script is tested in Blender 2.91 and 4.0, but should likely work in any version from
# 2.8-4.0 inclusive.

import bpy
import os
from mathutils import Vector
import math
from math import *

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)


# *** USER SETS ONLY THESE PARAMETERS ***
# Full file path to append FITS data from :
fitsblend = blenddir+'\\'+'FRELLED_M33_Isosufaces_ExportTesting.blend'

# Path to the text file produced during the conversion (contains material colours)
objectsfile = blenddir+'\\'+'FRELLEDVolumetricExportFile.txt'

# Apparent size of data set as it will appear to the viewer, in metres. Don't make this too
# large - frame rate plummets if the user is inside the volume !
dcubevisualsize = 0.5

# Initial camera position. The data is set to be at 1.5, 1.5, 0.0. Adjust this depending on
# where the user initially activates the VR server
camposx = 1.5
camposy = 0.0
camposz = 1.0
# *** NO MORE PARAMETERS FOR THE USER TO SET ***


# STAGE ONE - IMPORT THE OBJECTS
inputfile = open(objectsfile, 'r')
# First line of the input file will be the central position
firstline = inputfile.readline().split('LOCATION = ')[1]
str_locx, str_locy, str_locz = firstline.split()
locx = float(str_locx)
locy = float(str_locy)
locz = float(str_locz)


# Get a list of objects to import
objects_for_import = []

for line in inputfile:
    obname, matname, matR, matG, matB, matA, imtexpath = line.split(',')
    # Don't need to import the reverse angle images in EEVEE !
    if 'rev' not in obname:
        objects_for_import.append(obname)

# Manually add the parent empties
objects_for_import.append('3DXYEmpty')
objects_for_import.append('3DXZEmpty')
objects_for_import.append('3DZYEmpty') 

inputfile.close()


# Load the source Blender file
with bpy.data.libraries.load(fitsblend) as (data_from, data_to):
    # Append each object in the list to the current Blender file
    for object_name in objects_for_import:
        # Access the object by its index in the list (this seems to be the only way to
        # convert object names to actual objects for some reason)
        object_index = data_from.objects.index(object_name)
        data_to.objects.append(data_from.objects[object_index])

for obj in data_to.objects:
    if obj is not None:
        bpy.context.collection.objects.link(obj)


# STAGE TWO : GIVE THEM MATERIALS
# Ensure we're using the Eevee rendering engine
scn = bpy.context.scene
bpy.data.scenes[scn.name].render.engine = 'BLENDER_EEVEE'

# Clear all existing materials, so the script can easily be re-run
for mat in bpy.data.materials:
    bpy.data.materials.remove(mat)

# Create base material if needed
try:
    mat = bpy.data.materials.get('Base')
except:
    pass

# Create the base material, if needed
if mat==None:
    mat = bpy.data.materials.new('Base')

    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # CREATE NODES
    # In Eevee this creates the main Principled BSDF shader automatically. Retrieve it here
    # to make it easier to work with later
    pbsdfnode = nodes.get('Principled BSDF')
    
    # As we're importing from FRELLED for Blender 2.79, the meshes won't have UV maps, so
    # we need to manually specify the texture coordinates
    texcoordnode = nodes.new(type = 'ShaderNodeTexCoord') # Node name 'Texture Coordinate'
    texcoordnode.location = -925, 50 
    
    # Image texture node
    imagetextnode = nodes.new(type = 'ShaderNodeTexImage') # Node name 'Image Texture'
    imagetextnode.location = -525, 60
    # Disable mipmapping
    imagetextnode.interpolation = 'Closest'
    
    # Brightness/contrast node 
    bcnode = nodes.new(type = 'ShaderNodeBrightContrast') # Node name 'Bright/Contrast'
    bcnode.location = -200, 160
    
    # Maths node, used to multiply image transparency
    multaphanode = nodes.new(type = 'ShaderNodeMath') # Node name 'Math'
    multaphanode.location = -200, -85  
    multaphanode.operation = 'MULTIPLY'
    # No point setting the multiplication value here, we'll do that later when setting all
    # the material properties.
    
    # Mapping node, used to flip the images
    mapnode = nodes.new(type = 'ShaderNodeMapping') # Node name 'Mapping'
    # Flip image along its y-axis
    mapnode.inputs['Scale'].default_value = 1.0, -1.0, 1.0
    mapnode.location = -725, 110
    
    
    
    # CREATE NODE LINKS
    # Link texture coordinate to node to mapping node
    links.new(texcoordnode.outputs['Generated'], mapnode.inputs['Vector'])
    
    # Link mapping node to image texture
    links.new(mapnode.outputs['Vector'], imagetextnode.inputs['Vector'])
    
    # Link image texture colour output to b/c colour input
    links.new(imagetextnode.outputs['Color'], bcnode.inputs['Color'])
    # Link b/c colour output to emission colour of PBSDF - note Blender 2.91 calls this simply
    # 'Emission' but 4.0 calls it 'Emission Color'
    try:
        links.new(bcnode.outputs['Color'], pbsdfnode.inputs['Emission'])
    except:
        links.new(bcnode.outputs['Color'], pbsdfnode.inputs['Emission Color'])   
    
    # Link alpha output of texture to value input of multiply node - this latter must be done
    # by index value, not name, as the Math node sockets all have the same name !
    links.new(imagetextnode.outputs['Alpha'], multaphanode.inputs[0])
    # Link output of multiply node to alpha of PBSDF node
    links.new(multaphanode.outputs[0], pbsdfnode.inputs['Alpha'])
    
    
    # OTHER SETTINGS
    # Finally, set the material option for transparency to use Alpha Blend
    mat.blend_method = 'BLEND'
    
    # Enable backface culling, though not strictly needed
    mat.use_backface_culling = False
    mat.show_transparent_back = True


# Plane objects have already been imported. All we need do is give them the proper materials
# Go through the text file
importfile = open(objectsfile,'r')
# Skip first line
importfile.readline()
for line in importfile:
    # Skip headers and comments
    if '#' in line:
        continue
    
    # Ensure the line breaks are ignored
    line =  line.splitlines()
    # This makes 'line' a list. We then split it by a comma followed by a space
    # to get the different components
    objname   = line[0].split(',')[0]
    matname   = line[0].split(',')[1]
    matR      = line[0].split(',')[2]
    matG      = line[0].split(',')[3]
    matB      = line[0].split(',')[4]
    matA      = line[0].split(',')[5]
    imtexpath = line[0].split(',')[6]
    
    # Alternative, usual way of readling line
    #obname, matname, matR, matG, matB, matA, imtexpath = line.split()
                
     # Duplicate base material, load image texture
    mat = bpy.data.materials['Base'].copy()
    mat.name = matname    

    nodes = mat.node_tree.nodes
    teximagenode = nodes.get('Image Texture')
    
    image = bpy.data.images.load(imtexpath)
    teximagenode.image = image
     
    # Since we're appending from FRELLED, there will already be a material slot, so we
    # allocate the new material in slot 0  
    ob = bpy.data.objects[objname]
    ob.data.materials[0] = mat          
    # If there were no slots we'd do the following :
    #ob.data.materials.append(mat)
    
    # Also set the alpha, colours and emission
    nodes = mat.node_tree.nodes
    pbsdfnode = nodes.get('Principled BSDF')
        
    # Set alpha. Unlike isosurfaces, we have to use the Maths nodes here as this multiplies
    # the texture values
    #pbsdfnode.inputs['Alpha'].default_value  = float(matA)
    matalphanode = nodes.get('Math')
    matalphanode.inputs[1].default_value = float(matA)
    # We can't specify 'Value' for the Math node input, have to use indices as it appears that
    # all the input sockets in this case are given the same names !
    
    # Set diffuse colour to be solid white
    pbsdfnode.inputs['Base Color'].default_value = [1.0, 1.0, 1.0, 1.0]
    
    # Emission strength 1.0
    pbsdfnode.inputs['Emission Strength'].default_value = 1.0
    
    # Make selectable - we're going to need this for setting up the parent empty
    ob.hide_select = False
    
    
importfile.close()



# STAGE THREE - EMPTY, PARENTING AND SCALING
# Create the empty and name it
bpy.ops.object.empty_add(type='PLAIN_AXES')
scalempty = bpy.context.view_layer.objects.active
scalempty.name = 'Scaling Empty'
# Make it always appear in front of other objects so it will be easy to select
scalempty.show_in_front = True

# Position it at the coordinates from the input file
scalempty.location[0] = locx
scalempty.location[1] = locy
scalempty.location[2] = locz

# Let's make it 10% of the maximum size of the image planes
maxisodims = 0.0
for ob in bpy.data.objects:
    if 'Image' in ob.name:
        if max(ob.dimensions) > maxisodims:
            maxisodims = max(ob.dimensions)
            
scalempty.scale[0] = 0.1*maxisodims
scalempty.scale[1] = 0.1*maxisodims
scalempty.scale[2] = 0.1*maxisodims


# Deselect everything
bpy.ops.object.select_all(action='DESELECT')

# Parent all the isosurfaces to the empty. First select all the isosurfaces :
for ob in bpy.data.objects:
    if 'Image' in ob.name:
        ob.select_set(True)

# Make the scaling empty active
bpy.context.view_layer.objects.active = scalempty
# Parenting operator, keeping existing object transformations
bpy.ops.object.parent_set(type='OBJECT', keep_transform=True)

# Now we can set the position and scaling of the empty
scalempty.location[0] = 1.5
scalempty.location[1] = 1.5
scalempty.location[2] = 1.0

# Sacle of the empty is be half its dimensions. Initially the scale will be approximately 10%
# of the size of the data cube. We want the data size to be dcubevisualsize.
scalefactor = 0.2*(dcubevisualsize / scalempty.scale[0])
scalempty.scale[0] = scalempty.scale[0]*scalefactor
scalempty.scale[1] = scalempty.scale[1]*scalefactor
scalempty.scale[2] = scalempty.scale[2]*scalefactor

# Finally, add a camera
bpy.ops.object.camera_add()
camera = bpy.data.objects['Camera']

camera.location[0] = camposx
camera.location[1] = camposy
camera.location[2] = camposz

camera.rotation_euler[0] = radians(90.0)


# STAGE FOUR - TIDY UP
# Deselect everything
bpy.ops.object.select_all(action='DESELECT')

# Make the image planes unselectable
for ob in bpy.data.objects:
    if 'Image' in ob.name:
        ob.hide_select = True

# Make the background colour black
bpy.data.worlds['World'].node_tree.nodes['Background'].inputs['Color'].default_value = [0.0, 0.0, 0.0, 0.0]


# For reference :
# - To find the names of node input sockets :
# for input in matalphanode.inputs:
#    print(input.name)