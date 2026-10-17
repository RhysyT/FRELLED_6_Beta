# Use the FITS header to find the shortest projection, and set the export/import parameters to only load that direction

# Script executed by : FRELLEDGUI.py

import bpy
import imp

# Script imported as function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

CP = bpy.data.scenes['Blender Data'].custom_props

# Read the axes size parameters from the header file
fitsheadname = getheadername()
fitshead = open(fitsheadname,'r')
# The NAXIS parameters will ALWAYS be in the FITS header. If they're not, the script would have crashed long before now !
for line in fitshead:
    if 'NAXIS1' in line:
        sizex = float(line.split('=')[1])
    if 'NAXIS2' in line:
        sizey = float(line.split('=')[1])    
    if 'NAXIS3' in line:
        sizez = float(line.split('=')[1])
fitshead.close() 

# Now find whichever axis is the shortest and only operate on that one
slicesizes = [sizex,sizey,sizez]
minslice = min(slicesizes)
# Get a list of all indicies where the value is smallest (square cubes may have two identical axes)
indexPosList = [ i for i in range(len(slicesizes)) if slicesizes[i] == minslice ]

# Set all export/import buttons to false, so we only need set the true ones
CP.e_xy = False
CP.e_xz = False
CP.e_zy = False
CP.i_xy = False
CP.i_xz = False
CP.i_zy = False
        
# Now we can set which projections to import/export, since we've defined the array to have a fixed order
if indexPosList[0] == 0:
    CP.e_zy = True
    CP.i_zy = True
if indexPosList[0] == 1:
    CP.e_xz = True
    CP.i_xz = True            
if indexPosList[0] == 2:
    CP.e_xy = True
    CP.i_xy = True  