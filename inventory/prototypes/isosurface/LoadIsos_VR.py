# Script to import FRELLED isosurfaces in an EEVEE-friendly way for VR. User supplies the
# .blend file and the FRELLED-generated text file containg a list of objects and materials.
# They can also here set the range of transparencies as well as how large the data should
# appear, and the inital camera position. The scale and position can also be set interactively.

# This script is tested in both Blender 2.91 and 4.0. It will likely work in any Blender
# version 2.8-4.0 inclusive.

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
objectsfile = blenddir+'\\'+'FRELLEDIsoExportFile.txt'

# Minimum/maximum opacity level of the data (0 = nothing visible at all, 1 = brightest data
# shown as fully opaque
MinAlpha = 0.005
MaxAlpha = 0.1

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

## DEPRECATED - TOO SLOW !
## Now proceed line-by-line
#print('Getting list of objects to import...')
#for line in inputfile:
#   obname, matname, matR, matG, matB = line.split()
#   
#   with bpy.data.libraries.load(fitsblend) as (data_from, data_to):
#   	data_to.objects = [name for name in data_from.objects if obname in name]
#   	
#   # With the full list of objects to import, link them to the current collection
#   for obj in data_to.objects:
#   	if obj is not None:
#   		bpy.context.collection.objects.link(obj)

#inputfile.close()

#print('Done !')


# Get a list of objects to import
objects_for_import = []

for line in inputfile:
    obname, matname, matR, matG, matB = line.split()
    objects_for_import.append(obname)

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
    mat=bpy.data.materials.get('Base')
except:
    pass

# Create the base material, if needed
if mat==None:
    mat = bpy.data.materials.new('Base')

    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    
    # Use alpha blend for transparency
    mat.blend_method = 'BLEND'
    
    # We also need to enable backface culling, but this is enabled by default so not really. 
    # And somewhere we should set the background colour, but this isn't strictly necessary
    mat.use_backface_culling = False
    mat.show_transparent_back = True


# Go through isosurfaces to get the flux levels
flevels = []
for ob in bpy.data.objects:
    if 'isosurf' in ob.name:
        thisflux = float(ob.name.split('isosurf_')[1])
        flevels.append(thisflux)

fmin = min(flevels)
fmax = max(flevels)


# We'll convert the flux level to transparency by the fraction of the alpha range, i.e.
# y = mx +c, where c = fmin, so we get m :
m = (MaxAlpha - MinAlpha) / 1.0

for ob in bpy.data.objects:
    if 'isosurf' in ob.name:
        thisflux = float(ob.name.split('isosurf_')[1])
        
        # Convert flux to alpha based on flux and (user-set) alpha ranges
        ffrac = (thisflux - fmin) / (fmax - fmin)
        thisalpha = (m*ffrac) + MinAlpha
        
        # Duplicated base material
        mat = bpy.data.materials['Base'].copy()
        mat.name = str(ob.name)   

        nodes = mat.node_tree.nodes
        pbsdfnode = nodes.get('Principled BSDF')
        
        # Set alpha
        pbsdfnode.inputs['Alpha'].default_value  = thisalpha
        #pbsdfnode.inputs[19].default_value = thisalpha
        
        # Set diffuse colour to be solid white
        pbsdfnode.inputs['Base Color'].default_value = [1.0, 1.0, 1.0, 1.0]
        #mat.node_tree.nodes["Principled BSDF"].inputs[0].default_value = [1.0, 1.0, 1.0, 1.0]
        
        # If there were no existing materials
        #ob.data.materials.append(mat)
        # Since we have existing materials
        ob.data.materials[0] = mat 

# Finally, get and set the original colours from the text file (skip the first line)
inputfile = open(objectsfile, 'r')
inputfile.readline()

for line in inputfile:
    obname, matname, matR, matG, matB = line.split()
    
    Rcol = float(matR)
    Bcol = float(matG)
    Gcol = float(matB)
    
    # Rename just so we have consistency with the original file
    mat = bpy.data.materials[obname]
    mat.name = matname
    
    # Set the emission strength to be 1.0 and then set the colour from the file
    nodes = mat.node_tree.nodes
    pbsdfnode = nodes.get('Principled BSDF')
    pbsdfnode.inputs['Emission Strength'].default_value = 1.0
    
    # Earlier versions of Blender call the emission colour node simply "Emission", but later
    # versions more sensibly call it "Emission Color"
    try:
        pbsdfnode.inputs['Emission'].default_value = [Rcol, Bcol, Gcol, 1.0]
    except:
        pbsdfnode.inputs['Emission Color'].default_value = [Rcol, Bcol, Gcol, 1.0]
    
    # Set the value of the emission strength input socket
    #emission_strength_input_socket.default_value = 1.0	
    #mat.node_tree.nodes["Principled BSDF"].inputs[17].default_value = [Rcol, Bcol, Gcol, 1.0]

inputfile.close()


# NOTE - We can also specify the nodes by index rather than name, but this is less robust as
# the indices change frequently between Blender versions. For reference the basic syntax is :
# pbsdfnode.inputs[index].default_value = value
# Where "index" is the integer number of the index. Values to use here would be (Blender 2.91;
# Blender 4.0) :
# Alpha : 19; 4
# Base colour : 0; 0
# Emission strength : 18; 27
# Emission colour : 17 (2.91); 26


# Make the background colour black
bpy.data.worlds['World'].node_tree.nodes['Background'].inputs['Color'].default_value = [0.0, 0.0, 0.0, 0.0]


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

# Let's make it 10% of the maximum size of the isosurfaces
maxisodims = 0.0
for ob in bpy.data.objects:
    if 'isosurf' in ob.name:
        if max(ob.dimensions) > maxisodims:
            maxisodims = max(ob.dimensions)
            
scalempty.scale[0] = 0.1*maxisodims
scalempty.scale[1] = 0.1*maxisodims
scalempty.scale[2] = 0.1*maxisodims


# Deselect everything
bpy.ops.object.select_all(action='DESELECT')

# Parent all the isosurfaces to the empty. First select all the isosurfaces :
for ob in bpy.data.objects:
    if 'isosurf' in ob.name:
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


# FOR REFERENCE ONLY :
## Centre cursor to selection. Found this code online that avoids the context problems of using
## the operator
#context = bpy.context
#scene = context.scene 

#planes = context.selected_objects
#n = len(planes)
#assert(n)

#scene.cursor.location = sum([ob.matrix_world.translation for ob in planes], Vector()) / n


## Scene update :
# bpy.context.scene.update()
## 2.9+ : bpy.context.view_layer.update()