# Ensure the object is within the boundaries of the FITS file

# Script imported as function(s) in FRELLEDAnalysis.py; MakeFITSButton.py; MaskFITSButton.py

import bpy
import imp

# Internal script imported as function
import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch


def safetycheck(thisob):
    # Get the region size and position
    ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisob)

    # Convert to min/max values
    obminx = ox - (osx/2.0)
    obmaxx = ox + (osx/2.0)
    # Swapping Blender's y and z to have them in the standard FITS convention z = velocity
    obminy = oz - (osz/2.0)
    obmaxy = oz + (osz/2.0)
    obminz = oy - (osy/2.0)
    obmaxz = oy + (osy/2.0)
    
    # Get the FITS size
    sizex, sizey, sizez, stretchfac = getstretch('allcubesize')
    
    # Check if region is completely outside the FITS domain
    canbefixed = True
    
    # Check if region is full inside the FITS domain (so we don't have to print the warning message)
    fullyinside = False
    
    if obmaxx <= 0.0:
        canbefixed = False
    if obminx >= sizex:
        canbefixed = False
    if obmaxy <= 0.0:
        canbefixed = False
    if obminy >= sizey:
        canbefixed = False
    if obmaxz <= 0.0:
        canbefixed = False
    if obminz >= sizez*stretchfac:
        canbefixed = False    
    
    # If the region is fully outside, then no correction is possible - leave it alone
    if canbefixed == False:
        return False
    
    # If it's not fully outside, then it can be corrected
    if canbefixed == True:
        # First check if it's actually completely fine, in which case no correction is necessary
        if (obminx >= 0 and obmaxx <= sizex) and (obminy >= 0 and obmaxy <= sizey) and (obminz >= 0 and obmaxz <= (sizez*stretchfac)):
            fullyinside = True
            
        if fullyinside == False:
            print('Warning - object extends beyond FITS domain ! Attempting to correct...')
            # Three possibilities. Might partially overlap only the lower or upper boundary, or might overlap both.
        	# 1) Overlaps only the lower boundary
            if (obminx < 0.0 and obmaxx < sizex and obmaxx > 0.0):
                thisob.scale[0] = obmaxx
                thisob.location[0] = thisob.scale[0] / 2.0
    			
            if (obminy < 0.0 and obmaxy < sizey and obmaxy > 0.0):
                thisob.scale[2] = obmaxy
                thisob.location[2] = thisob.scale[2] / 2.0		
    		
            if (obminz < 0.0 and obmaxz < (sizez*stretchfac) and obmaxz > 0.0):
                thisob.scale[1] = obmaxz
                thisob.location[1] = thisob.scale[1] / 2.0
    			

            # 2) Overlaps only the upper boundary
            if (obminx > 0.0 and obminx < sizex and obmaxx > sizex):
                thisob.scale[0] = sizex - obminx
                thisob.location[0]  = sizex - thisob.scale[0] / 2.0
    			
            if (obminy > 0.0 and obminy < sizey and obmaxy > sizey):
                thisob.scale[2] = sizey - obminy
                thisob.location[2]  = sizey - thisob.scale[2] / 2.0
    		
            if (obminz > 0.0 and obminz < (sizez*stretchfac) and obmaxz > (sizez*stretchfac)):
                thisob.scale[1] = (sizez*stretchfac) - obminz
                thisob.location[1]  = (sizez*stretchfac) - thisob.scale[1] / 2.0
    		
    	
            # 3) Overlaps both upper and lower boundaries
            if (obminx < 0.0 and obmaxx > sizex):
                thisob.scale[0] = sizex
                thisob.location[0]  = sizex / 2.0
    			
            if (obminy < 0.0 and obmaxy > sizey):
                thisob.scale[2] = sizey
                thisob.location[2]  = sizey / 2.0

            if (obminz < 0.0 and obmaxz > (sizez*stretchfac)):
                thisob.scale[1] = (sizez*stretchfac)
                thisob.location[1]  = (sizez*stretchfac) / 2.0
    
    
        # After corrections (or lack of any need for corrections), return True so the external script can proceed
        return True