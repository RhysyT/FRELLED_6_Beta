# Get the spatial world coordinate system from the FITS header file

# Script imported as function(s) in FRELLEDAnalysis.py; QueryNEDButton.py; QuerySDSSButton.py; RealAxes.py; TakeMeThere.py;
# WhereAmI.py

import  bpy
import imp

# Script imported as a function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

def getcoordsystype():				
	# Open the FITS header to get the coordinate type. Default to unknown.
    coordtype = 'UNKNOWN'
    fitsheadname = getheadername()
    fitshead = open(fitsheadname,'r')
    for line in fitshead:
        # The "type" keyword will always be present, just have to remove the line break and exclude the other parameter
        # which also uses the same keyword (for the spectral axis)
        if 'TYPE' in line and 'CTYPE' not in line:
            coordtype = line.replace('\n','').split('=')[1]
    fitshead.close()
    
    return coordtype