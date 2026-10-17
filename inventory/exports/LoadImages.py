# Load the images into the appropriate texture slots. Also sets the scaling of the empties so that the images appear at the 
# correct size, and sets the layers of the visibility empties.

# Sparse sampling is accounted for by simply skipping the corresponding image planes. This is not as efficient as renaming 
# them, as it means that cubes larger than the number of blanks will be difficult to load. However it's very unlikely that 
# we'll ever want to load such monster cubes so it's not that much of a problem.

# Script executed by : ApplyVMaps.py; LoadDataButton.py

import bpy
import os
import imp

# Script imported as function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

# Change to the 2D or 3D scene (depracated - this is done externally)
bpy.context.screen.scene = bpy.data.scenes[CP.viewmode]

# Get current scene
scn = bpy.context.scene

# The scene name will be either 3D or 2D
mode = CP.viewmode

# FITS file name. We don't need the full path for this script, just the name of the file as that's used in the image file 
# names
fitsname = CP.fits_file

# Set the projections to import from the GUI buttons
import_xy = CP.i_xy
import_xz = CP.i_xz
import_zy = CP.i_zy

# Convert to a list
projlist = []
if import_xy == True:
    projlist.append('XY')
if import_xz == True:
    projlist.append('XZ')
if import_zy == True:
    projlist.append('ZY')
    
# List to hold the missing images (use CP.missingimagesflag to trigger)
missingimages = []
    

# By default, set all the projection empties to only be on layer 19, thus disabling the view of all projections. They are 
# individually re-enabled in the main subroutine
for proj in ['XY', 'XZ', 'ZY']:
    projemp = bpy.data.objects[mode+'Use'+proj]
    projemp.layers[19] = True
    projemp.layers[0:19] = [False]*19 # Have to provide a sequence of False
    

# Optionally we can overlay velocity colours as well as the main map. Not recommended unless using a greyscale main map. Also
# consider if we should allow the user to disable the main map or not
# Could force use of greyscale in main map by disabling its effect on colours if velocity maps are enabled
usevelcolours = CP.velocity_map

# Read the header, so we can get the axes size
headerfilename = getheadername()
headerfile = open(headerfilename,'r')
for line in headerfile:
    if 'NAXIS1' in line:
        sizex = int(line.split('=')[1])
    if 'NAXIS2' in line:
        sizey = int(line.split('=')[1])
    if 'NAXIS3' in line:
        sizez = int(line.split('=')[1])    				
headerfile.close()

# Optionally scale the data so that the Z-axis is equal to the X axis
stretchfac = 1.0
cubestretch = CP.do_stretch
if cubestretch == True:
    stretchfac = sizex/sizez
    
# Default is to use full sample, loading in every single image slice. Sparse sampling tries to load approximately the same 
# number of slices for each projection.
# Sparse sampling has two uses :
# 1) If the data has a strongly unequal aspect ratio, it can be helpful to sample the data so as to give rough equal (to the 
# shortest axis) number of images on each projection.
# 2) For previewing large data sets, it is useful to reduce the sampling along all axes.
# For the second, set the base level of sampling to be some integer greater than 1
xystepsize = 1
xzstepsize = 1
zystepsize = 1 

sparsesample = CP.sparse_sample

if sparsesample >=1:
    global slicesizes, minslice
    # Create array of sizes in fixed order. Then when we get the indices later on we'll automatically know which axes were 
    # used.
    slicesizes = [sizex,sizey,sizez]
    minslice = min(slicesizes)
    # Get a list of all indicies where the value is smallest (square cubes may have two identical axes)
    indexPosList = [ i for i in range(len(slicesizes)) if slicesizes[i] == minslice ]
    
    # We only need to alter the step sizes if the cube size ratio is >=2. We don't care which axis is smallest, we just need 
    # the ratio. So get this from the first entry in the list :
    if indexPosList[0] == 0:
        smallestsize = sizex
    if indexPosList[0] == 1:
        smallestsize = sizey
    if indexPosList[0] == 2:
        smallestsize = sizez
 
    if int(sizex/smallestsize) >= 2:
        zystepsize = (int(sizex/smallestsize) * zystepsize)

    if int(sizey/smallestsize) >= 2:
        xzstepsize = (int(sizey/smallestsize) * xzstepsize)
        
    if int(sizez/smallestsize) >= 2:
        xystepsize = (int(sizez/smallestsize) * xystepsize)
        
    # Multiply ALL step sizes equally by the sparse factor. This ensures even the smallest axis step is altered.
    xystepsize = xystepsize*sparsesample
    xzstepsize = xzstepsize*sparsesample
    zystepsize = zystepsize*sparsesample
        

# Useful for the script to have the file name without the extension
fitsprefix = fitsname.split('.fits')[0]


# Notes for scaling empties :
# EX = actual x-axis
# EY = actual z-axis (velocity channels)
# EZ = actual y-axis
# Recall also that the blanks are set to be separated by 1 unit anyway. This means the empties don't need any scaling along 
# certain axes.


def loadtextures(proj):
    global CP, mode, stretchfac, xystepsize, xzstepsize, zystepsize, fitsprefix, usevelcolours, fitsname
    global scn, sizex, sizey, sizez, stretchfac
    global missingimages
    
    # Set the number of images to load and the empty scaling
    if proj != 'Empty':
        thisemp = bpy.data.objects[mode+proj+'Empty']
    
        # Empty that sets projection visibility
        projemp = bpy.data.objects[mode+'Use'+proj]
    
    # Helps reduce DAG zero messages if we update the scene before setting layers
    bpy.context.scene.update()

    # Create lists of layers to display while running. If we don't do this, the parenting will not apply the scaling correctly.
    scnlayers = [False]*20
    scnlayers[4] = True         # Display the axes layer
    scn.layers = scnlayers
    
    # If we don't actually want to load images, but we have to call this module so that Sum Flux works (see main code below), 
    # then use a dummy entry
    if proj == 'Empty':
        nplanes = 0
        stepsize = 1
    
    if proj == 'XY':
        nplanes = sizez
        
        xylayers = [False]*20
        xylayers[0] = True
        xylayers[10] = True
        xylayers[19] = True
        
        scn.layers = xylayers
               
        thisemp.scale[0] = sizex
        thisemp.scale[1] = stretchfac
        thisemp.scale[2] = sizey
        
        projemp.layers[0] = True
        # Doesn't matter if they're also on layer 19, the view-checking script only checks if they're on the projection-
        # enabling layer or not
        
        stepsize = xystepsize
        
    if proj == 'XZ':
        nplanes = sizey
        
        xzlayers = [False]*20
        xzlayers[1] = True
        xzlayers[11] = True
        xzlayers[19] = True
        
        scn.layers = xzlayers
        
        thisemp.scale[0] = sizex
        thisemp.scale[1] = sizez*stretchfac
        thisemp.scale[2] = 1.0
        
        projemp.layers[1] = True
        
        stepsize = xzstepsize
        
    if proj == 'ZY':
        nplanes = sizex
        
        zylayers = [False]*20
        zylayers[2] = True
        zylayers[12] = True
        zylayers[19] = True
        
        scn.layers = zylayers
        
        thisemp.scale[0] = 1.0
        thisemp.scale[1] = sizez*stretchfac
        thisemp.scale[2] = sizey
        
        projemp.layers[2] = True        
        
        stepsize = zystepsize
        
    # For some reason nplanes may not be an integer. I don't know why this is happening but it is.
    nplanes = int(nplanes)
    
        
    # Force an update of the scene, just in case
    bpy.context.scene.update() 
    
       
    # Load the images. Make using either main or velocity images optional !  
    for i in range(0,nplanes,stepsize):
        obname = 'Image_'+proj+'_'+mode+'_'+str(i).zfill(3)
        
        # Load the main texture, if enabled (might want to just load the velocity map)
        if proj != 'Empty':
            # Evaluate whether to load the primary/secondary files separately
            if CP.use_main_textures == True and CP.do_main == True:
                tex = bpy.data.textures[obname]
                # If there's already an image loaded, remove it, otherwise Blender won't be able to access the new images 
                # correctly
                currentimage = tex.image
                if currentimage != None:
                    bpy.data.images.remove(currentimage)
                
                # Now we can load the image to the texture    
                imfilename = fitsprefix+'_'+proj+'_'+mode+'M1'+obname.split(mode)[1]+'.png'
                imdir = blenddir+'/'+proj+'/'
                # Only load it if the file exists
                if os.path.isfile(imdir+imfilename) == True:
                    img = bpy.data.images.load(imdir+imfilename)
                    tex.image = img
                # If it doesn't, set the flag and add the failed image path to the missing images list
                else:
                    CP.missingimagesflag = True
                    missingimages.append(imdir+imfilename)
                
            # Same for the second image, if in multi-volume mode
            if CP.multi_component == True and CP.multivol_mode == 'Volume' and CP.do_second == True:
                extratex = bpy.data.textures[obname+'_second']
                currentimage = extratex.image
                if currentimage != None:
                    bpy.data.images.remove(currentimage)
                    
                secondprefix = CP.second_fits_file.split('.fits')[0]+'_second'    
                imfilename = secondprefix+'_'+proj+'_'+mode+'M1'+obname.split(mode)[1]+'.png'
                imdir = blenddir+'/'+proj+'/'
                if os.path.isfile(imdir+imfilename) == True:
                    img = bpy.data.images.load(imdir+imfilename)
                    extratex.image = img
                else:
                    CP.missingimagesflag = True
                    missingimages.append(imdir+imfilename)                
                                 
            # Alter the material settings
            mat = bpy.data.materials[obname]
            if mode == '3D':
                mat.alpha = CP.alpha
            mat.diffuse_color = CP.base_colour
                
            # A lot of this can probably replaced with a call to SetTextureModes.py, but everything here is currently working
            # so I'm not touching this until the next major upgrade
            
            # Optionally load the velocity maps
            if usevelcolours == True:
                
                # Make the main map(s) no longer affect colour.
                # Get the material to get is associated texture. Materials have the same names as the objects.
                mat = bpy.data.materials[obname]
                mattex = mat.texture_slots[0]
                mattex.use_map_color_diffuse = False
                mattex = mat.texture_slots[1]
                mattex.use_map_color_diffuse = False
                mattex = mat.texture_slots[2]
                mattex.use_map_color_diffuse = False
                mattex = mat.texture_slots[3]
                mattex.use_map_color_diffuse = False
                
                # Enable the the velocity map and make it affect colour
                mat.use_textures[4] = True
                mattex = mat.texture_slots[4]
                mattex.use_map_color_diffuse = True
                
                # Now get the velocity texture and set the image and stuff
                veltex = bpy.data.textures['Vel'+obname]
                veldir = blenddir+'/VelMaps/'
                # Each channel has a different colour, but the other projections have only a single image each
                if proj == 'XY':
                    velimfilename = fitsprefix+'_Channel_'+str(i).zfill(3)+'.png'
                # Because of the way the planes are rotated, we can use the XZ image for the ZY projection too
                elif (proj == 'XZ') or (proj == 'ZY'):
                    velimfilename = fitsprefix+'_XZvcmap.png'
                
                # As with the main images, only try and load the velocity maps if they exist, otherwise set the flag and
                # missing images list
                if os.path.isfile(veldir+velimfilename) == True:
                    velimg = bpy.data.images.load(veldir+velimfilename)
                    veltex.image = velimg
                else:
                    CP.missingimagesflag = True
                    missingimages.append(veldir+velimfilename)                
                
            # Disable the velocity maps (necessary if were previously enabled)
            if usevelcolours == False:
                mat = bpy.data.materials[obname]
                # Disable the velocity map
                mattex = mat.texture_slots[4]
                mattex.use_map_color_diffuse = False
                mattex.use_map_alpha = False
                                              
                # Set colour and alpha contributions, and blending type
                # PRIMARY FILE - ALWAYS USED
                # 1) User wants the same blending type for colour and alpha
                if CP.maincolourmode == CP.mainalphamode:
                    # Disable the duplicate texture (first is always enabled)
                    mat.use_textures[1] = False
                    # Set the blending type
                    mat.texture_slots[0].blend_type = CP.maincolourmode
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
                
                # If we're using true multi-volume mode, proceed in the same way as for the primary file but on the second set
                # of textures
                if CP.multi_component == True and CP.multivol_mode == 'Volume':
                    # 1) User wants the same blending type for colour and alpha
                    if CP.secondcolourmode == CP.secondalphamode:
                        # Disable the duplicate texture (first is always enabled)
                        mat.use_textures[3] = False
                        # Set the blending type
                        mat.texture_slots[2].blend_type = CP.secondcolourmode
                        # Set the colour and transparency factors
                        mat.texture_slots[2].diffuse_color_factor = CP.secndcolr
                        mat.texture_slots[2].alpha_factor = CP.secndalph
                    
                    # 2) User wants different blending types for colour and alpha
                    if CP.secondcolourmode != CP.secondalphamode:
                        # Enable the duplicate texture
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
                         
        
        # Make the planes visible (all blanks are hidden by default)
        ob = bpy.data.objects[obname]
        ob.hide = False
        ob.hide_render = False
        
        # Same for reverse angle images, in 3D mode
        if mode == '3D' and proj != 'Empty':
            ob = bpy.data.objects['Image_'+proj+'_'+mode+'_'+str(i).zfill(3)+'_rev']
            ob.hide = False
            ob.hide_render = False
                
        
    # Hide any extra planes left over (previous operations may have had different ranges, especially if previously loaded a
    # different cube). Go through all objects. If have name of the correct format, and n >= nplanes, hide
    if proj != 'Empty':
        goodname = 'Image_'+proj+'_'+mode+'_'
        for ob in bpy.data.objects:
            if goodname in ob.name:
                obn = int(ob.name.split('_')[3])
                if obn >= nplanes:
                    ob.hide = True
                    ob.hide_render = True
        
    # But we may also have image planes within the size range which are still visible, especially if using sparse sampling 
    # and/or cubes of different sizes. To robustly ensure only the current cube is visible, go through the image textures, 
    # which are named similarly to the objects and materials. Compare the image file filename with the cube and thus set the
    # corresponding object's visibility.
    # No need to adjust selection status as this is already set by the plane creation script. We'll need more secure checks
    # that the image planes really do need to be hidden, as we might also create flux maps and so on.
    
    loadedfitsname = fitsname.split('.fits')[0]
    
    # Get a list of currently shown layers
    scnlayers = scn.layers
    # Temporarily show all layers
    scn.layers = [True]*20
       
    for tex in bpy.data.textures:
        
        # By default assume the texture isn't an image type (or we could just get it directly maybe ?)
        imagename = None
        # X-ray material has one non-image texture which we must not alter
        if tex.type == 'IMAGE':
            if tex.image != None:
                imagename = tex.image.name
                
            if (imagename != None) and ('Image' in imagename):      
                if loadedfitsname in imagename:
                    obnamefront = tex.name
                    obnameback = tex.name+'_rev'
                    
                    ob = bpy.data.objects[obnamefront]
                    ob.hide = False
                    ob.hide_render = False
                    
                    if mode == '3D':
                        ob = bpy.data.objects[obnameback]
                        ob.hide = False
                        ob.hide_render = False
                    
                if loadedfitsname not in imagename:
                    obnamefront = tex.name
                    obnameback = tex.name+'_rev'
                    
                    ob = bpy.data.objects[obnamefront]
                    ob.hide = True
                    ob.hide_render = True
                    
                    if mode == '3D':
                        ob = bpy.data.objects[obnameback]
                        ob.hide = True
                        ob.hide_render = True
                
    # Restore original layers
    scn.layers = scnlayers
            
    
# We still need to run this module even if no projections have been selected at all (export AND import), otherwise the Sum 
# Flux option crashes for reasons best known to itself. So create a dummy entry that doesn't do anything - no images will be
# loaded.     
if projlist == []:
    projlist = ['Empty']
      
for proj in projlist:
    loadtextures(proj)
    

# Set default view of only the axis layer (correct view will be set via the modal script)    
scnlayers = [False]*20
scnlayers[4] = True         # Display the axes layer
scn.layers = scnlayers


# To make it easier to navigate, set the cursor position
# Blender has a silly procedure for getting the space but this seems to be the only way
for thing in bpy.context.window.screen.areas:
    if thing.type == 'VIEW_3D':
        space = thing 
space.spaces[0].cursor_location =[sizex/2.0,(sizez*stretchfac)/2.0,(sizey/2.0)]


# Delete the missing images file if it exists. Do this regardless of whether any errors occured or not - if no errors, we
# don't want this file to exist and cause confusion, whereas if errors did occur, the file will be created below anyway
if os.path.exists('MissingImages.txt') == True:
    os.remove('MissingImages.txt')

# If any images were not found, save the list to a file and warn the user
if CP.missingimagesflag == True:
    # First save the missing image expected file paths to a file.
    missingimagesfile = open('MissingImages.txt','w')
    for thing in missingimages:
        missingimagesfile.write(thing+'\n')
    missingimagesfile.close()        
        
    # Warn the user about the missing images (calling a popup here doesn't work for some reason, this is done in the GUI
    # script instead)
    print('WARNING ! Not all images could be loaded. See the "MissingImages.txt" files for a list of all the image files that were problematic. This can happen if the files were deleted externally, or if the sparse sampling factor was changed.')