# Checks the FITS header to see if it has a valid WCS or not

# Script executed by : GenerateRegionMapButton.py; TakeMeThere.py; WhereAmI.py

import os
import imp

# Script imported as a function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props

# Assume valid WCS as a default
CP.good_wcs = True

# Check if the FITS header exists
fitsheadername = getheadername()
if os.path.isfile(fitsheadername) == True:
    infile = open(fitsheadername,'r')
    for line in infile:
        if 'UNKNOWN' in line or '=9999.0' in line:
            CP.good_wcs = False
            
    infile.close()
            
# If the file doesn't exist, assume no WCS, though other checks should avoid this
if os.path.isfile(fitsheadername) == False:
    CP.good_wcs = False