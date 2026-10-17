# Checks if we have enough blank planes available to load the file with the given settings. If not, it sets an in-scene 
# parameter which the main script will check and then call the CreateBlanks script to rebuild the planes.

# To ensure the script is as robust as possible, this doesn't just check the number of existing blanks is correct. Instead it 
# checks if every single object actually does exist, just in case the user has somehow deleted one.

# Script run by : LoadDataButton.py

import bpy
import imp

# Script imported as a function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

# In 3D mode we need to check if a sufficient number of blanks exist. In 2D mode we just have to check that a single blank 
# exists for each projection
mode = bpy.data.scenes['Blender Data'].custom_props.viewmode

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

# Get projections we want to load
import_xy = bpy.data.scenes['Blender Data'].custom_props.i_xy
import_xz = bpy.data.scenes['Blender Data'].custom_props.i_xz
import_zy = bpy.data.scenes['Blender Data'].custom_props.i_zy

# Convert to a list
projlist = []
if import_xy == True:
    projlist.append('XY')
if import_xz == True:
    projlist.append('XZ')
if import_zy == True:
    projlist.append('ZY')
    
# In 2D mode we may as well check everything since there's only ever 1 image per projection
if mode == '2D':
    projlist = ['XY', 'XZ', 'ZY']

# Set the step size for each projection, accounting for whether sparse mode is enabled or not
xystepsize = 1
xzstepsize = 1
zystepsize = 1 

sparsesample = bpy.data.scenes['Blender Data'].custom_props.sparse_sample

if sparsesample == True:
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
        zystepsize = int(sizex/smallestsize) * zystepsize

    if int(sizey/smallestsize) >= 2:
        xzstepsize = int(sizey/smallestsize) * xzstepsize
        
    if int(sizez/smallestsize) >= 2:
        xystepsize = int(sizez/smallestsize) * xystepsize
        

# Do the actual object check
def checkobjects(proj):
    # Set the number of images required and the step size

    if proj == 'XY':
        nplanes = sizez        
        stepsize = xystepsize
        
    if proj == 'XZ':
        nplanes = sizey
        stepsize = xzstepsize
        
    if proj == 'ZY':
        nplanes = sizex   
        stepsize = zystepsize
    
    # Override in 2D mode, which will only ever require one single plane
    if mode == '2D':
        nplanes = 1
        stepsize = 1
       
    # Check if the objects exist. If a single object is missing, set the check property and stop the script. To make this even
    # more robust, we should also check if the materials and textures exist.  
    for i in range(0,nplanes,stepsize):
        obname = 'Image_'+proj+'_'+str(mode)+'_'+str(i).zfill(3)

        # Check if the object exists. Note that this does not return True or False in the usual way, but either the object 
        # itself or None.
        if bpy.data.objects.get(obname) is None:
            bpy.data.scenes['Blender Data'].custom_props.enough_blanks = False
            # Setting the enough_blanks parameter is enough to halt things here, no need to explicitly raise an exception

  
for proj in projlist:
    checkobjects(proj)



