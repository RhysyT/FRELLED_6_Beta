# Create sets of blank image planes with materials and textures already set up, but with no images loaded. Parents them to 
# empties for scaling. Other scripts can then :
# - Create the images
# - Load in the required images
# - Toggle the visibility of the required number of images
# - Apply the stretching, if necessary
# And we also have to work out how to account for sparse sampling. Either rename the objects/materials/textures, or adjust the
# scaling to compensate for the gaps.

# NOTE : This script is designed for the on-the-fly creation of blanks, for the case where the preset number is 
# insufficient. For maximum efficiency this script creates ONLY the required number of blanks. To create the presets, use the 
# CreateBlanks_basic script instead !

# Functionality is different in 3D and 2D mode. 3D mode creates the necessary number of blanks depending on the specific FITS 
# file and projections requested. 2D mode creates only one blank in each projection since creating one object is very fast.
# Display of the image planes is done via visibility, which is faster than setting layers as in previous versions of FRELLED 
# (although layer movement is now also faster).

# Script executed by : LoadDataButton.py

import bpy
import glob
import os
import numpy
import imp

# Script imported as a function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

# Change to the 2D or 3D scene (this is also done externally, but just in case)
bpy.context.screen.scene = bpy.data.scenes[bpy.data.scenes['Blender Data'].custom_props.viewmode]

# Get current scene
scn = bpy.context.scene

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

# Don't really need this as we'll always create the full set
projlist = ['XY','XZ','ZY']

# Functionality is quite different in 3D and 2D mode.
mode = bpy.data.scenes['Blender Data'].custom_props.viewmode

# Read the header, so we can get the axes size	
headerfilename = getheadername()
headerfile = open(headerfilename,'r')
for line in headerfile:
    if 'NAXIS1' in line:
        nzyblanks = int(line.split('=')[1])
    if 'NAXIS2' in line:
        nxzblanks = int(line.split('=')[1])
    if 'NAXIS3' in line:
        nxyblanks = int(line.split('=')[1])    				
headerfile.close()

# In 2D mode, override the number of blanks - we only need one in each projection. We use -1 because the for loop is desgined
# to create one more than strictly necessary in 3D mode (we use the same for loop in both modes, but have to ensure it works
# correctly in each)
if mode == '2D':
    nxyblanks = -1
    nxzblanks = -1
    nzyblanks = -1


# Set invisible empties to tell us which projections we want to see. These are also used in the viewing script to decide
# which layers to display. They are left on their default viewing-enabled layers here, as they are automatically set to layer
# 19 in LoadImages.py, which then puts them on their correct layers individually
for proj in projlist:
    # Try and retrieve existing empties. If they don't exist, create them.
    try:
        thisemp = bpy.data.objects[mode+'Use'+proj]       
    except :
        thisemp = bpy.data.objects.new(mode+'Use'+proj, None )
        bpy.context.scene.objects.link(thisemp)
    
    # Set which layers the empties should be on    
    thisemplays = [False]*20
    # Ensure they're always on at least one layer
    thisemplays[19] = True
    
    if proj == 'XY':
        thisemplays[0] = True
    if proj == 'XZ':
        thisemplays[1] = True        
    if proj == 'ZY':
        thisemplays[2] = True
        
    thisemp.layers = thisemplays
    thisemp.hide = True


# Create/retrieve empties used for scaling
xyemp = bpy.data.objects.get(mode+'XYEmpty')

if xyemp == None:
    # Can do it this way, but this will deselect everything and make it active, also places it at the cursor position
    #bpy.ops.object.empty_add(type='PLAIN_AXES')
    
    # Better to do this trick of setting object data to be None, which creates an empty with the  default type of plain axes
    # at the origin
    xyemp = bpy.data.objects.new(mode+'XYEmpty', None )
    bpy.context.scene.objects.link(xyemp)
    
# Put the empty on a non-visible layer so the relationship lines aren't visible. Generate a full list of layers, set the 
# required layer, then use this list to set the object's layers (have to generate list first since object must appear on at 
# least one layer)
xyemplayers = [False]*20
xyemplayers[19] = True
xyemp.layers = xyemplayers
# Additional reference note : when setting object layers, must generate a sequence - can't simply set array = True, which 
# would be sensible    

# Hide the object and make it unselectable. Can still access it via Python. No need to hide it from renders since it has no 
# mesh data.
xyemp.hide = True
xyemp.hide_select = True
    
    

xzemp = bpy.data.objects.get(mode+'XZEmpty')
if xzemp == None:
    xzemp = bpy.data.objects.new(mode+'XZEmpty', None )
    bpy.context.scene.objects.link(xzemp)
    
xzemp.hide = True
xzemp.hide_select = True

xzemplayers = [False]*20
xzemplayers[19] = True 
xzemp.layers = xzemplayers
    
  

zyemp = bpy.data.objects.get(mode+'ZYEmpty')
if zyemp == None:
    zyemp = bpy.data.objects.new(mode+'ZYEmpty', None )
    bpy.context.scene.objects.link(zyemp)
    
zyemp.hide = True
zyemp.hide_select = True

zyemplayers = [False]*20
zyemplayers[19] = True 
zyemp.layers = zyemplayers 


# Set scale of all scaling empties to be 1. The correct scaling will be set when we load the images.
emplist = [bpy.data.objects[mode+'XYEmpty'], bpy.data.objects[mode+'XZEmpty'], bpy.data.objects[mode+'ZYEmpty']]
for thisemp in emplist:
    thisemp.scale[0] = 1.0
    thisemp.scale[1] = 1.0
    thisemp.scale[2] = 1.0
    # Ideally, we should also set the dimensions of existing objects in case they were incorrectly altered, however this is a
    # remote possibility so let's not bother


# Deselect everything     
bpy.ops.object.select_all(action='DESELECT')

    
def importfits(proj):
    global nblanks, mode, numpy, xyemp, xzemp, zyemp, nxyblanks, nxzblanks, nzyblanks
    # Disable all layers except the axes layer. The correct layers to show will be set in each projection
    # (Note that to get value have to do layers[:])
    scnlayers = [False]*20
    scnlayers[4] = True
    scn.layers = scnlayers
    
    # Likewise, set lists of layers for the objects themselves. True values are set when the objects are imported.
    laylistfirst = [False]*20
    laylistrev   = [False]*20
    
    # Create the layer lists to hold the first and duplicate reverse images. Also set which layers need to be visible - some 
    # Blender operations rely on selected objects being visible.
    # Generate layers the hard way here; only need to do this once so no advantage to using a nicer method
    if proj == 'XY':
        scnlayers[0] = True
        scnlayers[10] = True
        scn.layers = scnlayers 
           
        # Layers for first image set
        laylistfirst[0] = True
        # Layers for duplicate reverse images
        laylistrev[10] = True
        
        nblanks = nxyblanks

    if proj == 'XZ':
        laylistfirst[1] = True
        laylistrev[11] = True
        scn.layers[1] = True
        scn.layers[11] = True
        
        nblanks = nxzblanks
      
    if proj == 'ZY':
        laylistfirst[2] = True
        laylistrev[12] = True
        scn.layers[2] = True
        scn.layers[12] = True
        
        nblanks = nzyblanks


    print('Creating '+str(proj)+' image planes...')
    
    
    # Image planes are set in position and scaled (to have dimensions of unity) so that we can just scale the empties to set 
    # their correct sizes    
    # Do one extra blank just to make sure (+2 since Python counts from zero)
    for i in range(0,nblanks+2):
        print('Creating image blank', proj, i)
        bpy.ops.mesh.primitive_plane_add()
        ob = bpy.context.selected_objects[0]
        
        ob.name = 'Image_'+proj+'_'+mode+'_'+str(i).zfill(3)
      
        if proj == 'XY':
            ob.location[0] = 0.5
            ob.location[2] = 0.5
            ob.location[1] = i 
            
            ob.scale[0] = 0.5
            ob.scale[1] = 0.5
            ob.scale[2] = 0.5
         
            ob.rotation_euler[0] = numpy.radians(90.0)
            
            # Parent to the empty for scaling
            ob.parent = xyemp
            
        if proj == 'XZ':
            ob.location[0] = 0.5
            ob.location[2] = i
            ob.location[1] = 0.5 
      
            ob.scale[0] = 0.5
            ob.scale[1] = 0.5
            ob.scale[2] = 0.5
            
            # Rotation set to zero in all axes by default so no need to set it explicitly
            
            ob.parent = xzemp
        
        if proj == 'ZY':
            ob.location[0] = i
            ob.location[2] = 0.5
            ob.location[1] = 0.5
      
            ob.scale[0] = 0.5
            ob.scale[1] = 0.5
            ob.scale[2] = 0.5
                
            ob.rotation_euler[1] = numpy.radians(-90.0) 
            
            ob.parent = zyemp
              
      
        # Create the material
        mat = bpy.data.materials.new(name=ob.name)
        mat.use_shadeless = True
        mat.diffuse_color = [1.0,1.0,1.0]
        # In 3D mode we need transparency
        if mode == '3D':
            mat.use_transparency = True
            mat.transparency_method = 'Z_TRANSPARENCY'
            mat.alpha = 0.1
      
        # Create three textures. The first one provides the map from the primary FITS file
        # The second provides the map from the secondary FITS file
        # The third provides the velocity map
        # Note - while only three images will be used, FIVE texture slots will be used. This is because the two main maps can 
        # be used to affect colour and alpha separately, if the user desires, though each uses one image
        maintex = bpy.data.textures.new(ob.name, 'IMAGE')
        secondtex = bpy.data.textures.new(ob.name+'_second', 'IMAGE')
        veltex  = bpy.data.textures.new('Vel'+ob.name, 'IMAGE')
        
        # Set how the textures affect the material
        # Texture slot number to assign texture
        slot = 0
        for tex in [maintex,secondtex,veltex]:
            # Set texture filtering
            tex.use_mipmap = False
            tex.use_interpolation = False
            tex.filter_type = 'BOX'
            tex.filter_size = 0.1

            # Add the texture to the material slot (or maybe use the append method instead ?)
            # "Tex" is the texture itself. "Mattex" is how that texture is applied to the material.
            mat.texture_slots.add()
            mattex = mat.texture_slots[slot]
            mattex.texture = tex
            
            # Set how the texture is applied and what it does
            mattex.texture_coords = 'ORCO'
            # In 3D mode main and secondary textures affect both colour (enabled by default) and transparency (must be set 
            # explicitly)
            if slot <= 3 and mode == '3D':
                mattex.use_map_alpha = True #use_map_colour_diffuse is on by default, no need to set
                mattex.blend_type = 'MULTIPLY'   
                # PIL images are upside-down
                mattex.scale[1] = -1 
                         
            # We need two textures for the main and secondary, in case the user wants to mix and match colour/alpha blending 
            # modes
            if tex == maintex or tex == secondtex:
                mat.texture_slots.add()
                mattex = mat.texture_slots[slot+1]
                mattex.texture = tex
                mattex.use_map_alpha = True # use_map_colour_diffuse to set colour, though enabled by default anyway
                mattex.blend_type = 'MULTIPLY'
                mattex.texture_coords = 'ORCO'
                # Disable the second texture by default
                mat.use_textures[slot+1] = False    
                # PIL images are upside-down
                mattex.scale[1] = -1 
                
            # Velocity texture only affects colour - doesn't have to be explicitly set, just need to give it a different 
            # colour blending
            if (slot == 4):
                mattex.blend_type = 'MULTIPLY'
                # PIL images are upside-down
                mattex.scale[1] = -1 

      
            # Advance to the next slot. The velocity texture is always last, so we don't have to worry about differentiating            
            slot = slot + 2
        
        # Code to do image textures was found here
        #http://web.purplefrog.com/~thoth/blender/python-cookbook/load-image-texture.html
           
        # Assign the material to the object
        ob.data.materials.append(mat)
        
        # Set the object's layers
        ob.layers = laylistfirst
    
    print('Done !')
       
       
    # In 3D mode, we need to create the duplicates so we can see the planes from the reverse angle.
    if mode == '3D':
        print('Creating duplicates...')
        # First deselect everything :
        bpy.ops.object.select_all(action='DESELECT')
          
        # Go through all objects and get those of the correct name
        for ob in bpy.data.objects:
            if 'Image_'+proj+'_3D' in ob.name:
                ob.select = True
            
        # Duplicate all selected objects. Also deselects the originals and selects the duplicates   
        bpy.ops.object.duplicate()
            
        # Go through all selected objects. Rename them (duplication adds .001 extension) and put them on their new layer
        for ob in bpy.context.selected_objects:
            oldname = ob.name
            nameprefix = oldname.split('.001')[0]
            newname = nameprefix+'_rev'      
            ob.name = newname
            ob.layers = laylistrev
   
   
    # Deselect everything again     
    bpy.ops.object.select_all(action='DESELECT')
    
    # No active objects
    bpy.context.scene.objects.active = None
    
        
    # Set the view back to the axes layer
    scnlayers = [False]*20
    scnlayers[4] = True
    scn.layers = scnlayers

    bpy.context.scene.update()
    
    # Go through all the image planes and empties and make them impossible to select. Also hide them from view (visibiity will
    # be set when loading the images)
    for ob in bpy.data.objects:
        if 'XY' in ob.name or 'XZ' in ob.name or 'ZY' in ob.name:
            ob.hide_select = True
            # Only need to hide the 3D planes, 2D planes will always need to be visible
            if mode == '3D':
                ob.hide = True
                ob.hide_render = True
    
    #https://programtalk.com/python-examples/bpy.ops.view3d.view_persportho/
    #https://github.com/trevortomesh/Blender-Python-Learning-Environment/blob/master/BPyLE/lin/blenderPyLE-2.64a-linux64/2.64/scripts/startup/bl_ui/space_view3d.py
    #https://repo.cse.taylor.edu/cgearhar/RenderFarm/blob/57cb8f5087216c0f218d0d089842b027553dc947/functions/common_functions.py
    
    print('Done !')
  
  
for slicedir in projlist:
    importfits(slicedir) 