# Separate script to load the 2D images in, since the procedure is somewhat different to the 3D version (confusing to have so 
# many if loops)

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

# Change to the 2D or 3D scene (depracted - this is done externally)
bpy.context.screen.scene = bpy.data.scenes[CP.viewmode]

# Get current scene
scn = bpy.context.scene

# The scene name will be either 3D or 2D
mode = CP.viewmode

# FITS file name. We don't need the full path for this script, just the name of the file as that's used in the image file 
# names
fitsname = CP.fits_file

# Useful for the script to have the file name without the extension
fitsprefix = fitsname.split('.fits')[0]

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

# List of any missing image files    
missingimages = []    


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


# By default, set all the projection empties to only be on layer 19, thus disabling the view of all projections. They are 
# individually re-enabled in the main subroutine below.
for proj in ['XY', 'XZ', 'ZY']:
    projemp = bpy.data.objects[mode+'Use'+proj]
    projemp.layers[19] = True
    projemp.layers[0:19] = [False]*19 # Have to provide a sequence of False


# Optionally scale the data so that the Z-axis is equal to the X axis
stretchfac = 1.0
cubestretch = CP.do_stretch
if cubestretch == True:
    stretchfac = sizex/sizez
    
    
def loadtextures(proj):
    global CP, mode, stretchfac, xystepsize, xzstepsize, zystepsize, fitsprefix, fitsname, scn
    # Set the number of images to load and the empty scaling
    thisemp = bpy.data.objects[mode+proj+'Empty']

    # Helps reduce DAG zero messages if we update the scene before setting layers
    bpy.context.scene.update()
    
    # Create lists of layers to display while running. If we don't do this, the parenting will not apply the scaling correctly
    scnlayers = [False]*20
    scnlayers[4] = True         # Display the axes layer
    scn.layers = scnlayers
    
    # Stretch the data to the correct proportions by scaling the empties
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
        
        # Enable the empty that sets the layer visibility
        projemp = bpy.data.objects[mode+'Use'+proj]
        projemp.layers[0] = True
        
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
        
        # Enable the empty that sets the layer visibility
        projemp = bpy.data.objects[mode+'Use'+proj]
        projemp.layers[1] = True        
        
        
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
        
        # Enable the empty that sets the layer visibility
        projemp = bpy.data.objects[mode+'Use'+proj]
        projemp.layers[2] = True
        
    
    # Force an update of the scene, just in case
    bpy.context.scene.update() 
    
    
    # Now we can actually load the image textures. In 2D mode there is only ever 1 image plane per projection
    obname = 'Image_'+proj+'_'+mode+'_000'
    
    # Make the object visible (presumably this script is only called when we want to see something !)
    ob = bpy.data.objects[obname]
    ob.hide = False
    ob.hide_render = False
    
    # Load the main texture, if enabled (might want to just load the velocity map)
    if CP.use_main_textures == True:
        maintex = bpy.data.textures[obname]
        # If there's already an image loaded, remove it, otherwise Blender won't be able to access the new images correctly
        currentimage = maintex.image
        if currentimage != None:
            bpy.data.images.remove(currentimage)
        imfilename = fitsprefix+'_'+proj+'_'+mode+'M1_000.png'  # Image sequence will always start from 0
        imdir = blenddir+'/'+proj+'/'
        
        # Only try and load the image file if it exists. This is crucial for the 0th image but less important for any others
        # in the sequence - if the user changes to a blank frame they'll just see a pink square.
        if os.path.isfile(imdir+imfilename) == True:
            img = bpy.data.images.load(imdir+imfilename)
            maintex.image = img
            #bpy.data.images[imfilename].source = 'SEQUENCE'
            img.source = 'SEQUENCE'
        
            # These will need to account for projection and maybe sparse sampling...
            maintex.image_user.frame_start = 1
            maintex.image_user.frame_offset = -1
            maintex.image_user.frame_duration = nplanes
            maintex.image_user.use_auto_refresh = True
            
            # Check for any other missing images in the sequence and store them in a list, setting a flag to warn the user
            for i in range(int(nplanes)):
                nthimfilename = fitsprefix+'_'+proj+'_'+mode+'M1_'+str(i).zfill(3)+'.png'
                
                if os.path.isfile(imdir+nthimfilename) == False:
                    CP.missingimagesflag = True
                    missingimages.append(imdir+nthimfilename)
        
        # If the 0th image isn't loaded, set the flag to warn the user (this is handled in the MainLoadButton routine in the
        # FRELLEDGUI.py script), but also print out to the terminal that this is a particular problem because the 0th file is
        # extra important
        else:            
            CP.missingimagesflag = True
            print('ERROR : First image in the sequence not found ! In 2D mode this is essential and no other images can be loaded without it.')
            # Also append this file to the list of missing images
            missingimages.append(imdir+imfilename)

       
    # Velocity is different since we only use a sequence for the channels
    # Get the velocity directory
    if CP.velocity_map == True:
        vimdir = blenddir+'/VelMaps/'
        # Get the velocity texture
        veltex = bpy.data.textures['VelImage_'+proj+'_'+mode+'_000']

        if proj == 'XY':
            vimfilename = fitsprefix+'_Channel_000.png'  # Image sequence will always start from 0            
            
            # Only try and load the image file if it exists. This is crucial for the 0th image but less important for any 
            # others in the sequence - if the user changes to a blank frame they'll just see a pink square.
            if os.path.isfile(vimdir+vimfilename) == True:
                vimg = bpy.data.images.load(vimdir+vimfilename)
                veltex.image = vimg
                vimg.source = 'SEQUENCE'
                    
                veltex.image_user.frame_start = 1
                veltex.image_user.frame_offset = -1
                veltex.image_user.frame_duration = nplanes
                veltex.image_user.use_auto_refresh = True
                
                # Check for any other missing images in the sequence and store them in a list, setting a flag to warn the user
                for i in range(int(nplanes)):
                    nthvimfilename = fitsprefix+'_Channel_'+str(i).zfill(3)+'.png'
                    
                    if os.path.isfile(vimdir+nthvimfilename) == False:
                        CP.missingimagesflag = True
                        missingimages.append(vimdir+nthvimfilename)                
        
        # For the XY and ZY projections we only need a single velocity image for all slices, not a sequence as for channels    
        elif (proj == 'XZ') or (proj == 'ZY'):
            vimfilename = fitsprefix+'_XZvcmap.png'  # Image sequence will always start from 0            
            
            # Again, only try and load if the file exists, otherwise record it as missing
            if os.path.isfile(vimdir+vimfilename) == True:
                vimg = bpy.data.images.load(vimdir+vimfilename)
                veltex.image = vimg
            
            else:
                CP.missingimagesflag = True
                missingimages.append(vimdir+vimfilename)

    
    # At this point we've checked for all possible missing images, so now we can write the list to a file
    if CP.missingimagesflag == True:
        missingimagesfile = open('MissingImages.txt','w')
        for thing in missingimages:
            missingimagesfile.write(thing+'\n')
        missingimagesfile.close() 

            
    # In 3D mode, enabling/disabling the velocity maps sets the texture blending modes as well. Not really any need to do this
    # in 2D mode - can simply set the velocity texture to None. Only have to deal with the Blender texture, not the image file
    # itself, so the procedure is the same for all three projections
    if CP.velocity_map == False:
            vimdir = blenddir+'/VelMaps/'
            # Get the velocity texture
            veltex = bpy.data.textures['VelImage_'+proj+'_'+mode+'_000']
            # Set it to None (nothing assigned)
            veltex.image = None        
        
        
    # Restore original layers
    scn.layers = scnlayers

                     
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