# Position the cursor at the centre of the cube

# Script executed by : FRELLEDAnalysis.py 

import bpy

# Internal scripts imported as functions
import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props


# Get the XYZ sizes of the file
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

# We may have used stretching on the velocity axis
stretchfac = getstretch('onlystretch')
   
# Get the 3D space to access the cursor position
for thing in bpy.context.window.screen.areas:
    if thing.type == 'VIEW_3D':
        space = thing 

space.spaces[0].cursor_location[0] = sizex/2.0
space.spaces[0].cursor_location[2] = sizey/2.0        
space.spaces[0].cursor_location[1] = (sizez/2.0)*stretchfac

# Also set the GUI value; in 2D mode these will also set the frame
AP.xx = int(sizex/2.0)
AP.yy = int(sizey/2.0)
AP.zz = int(sizez/2.0)