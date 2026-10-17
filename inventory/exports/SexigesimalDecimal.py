# Converts the sexigesimal entries to decimal entries

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal script imported as a function
import DecimalCoords
imp.reload(DecimalCoords)
from DecimalCoords import decmconvert

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Call the external function to convert the sexigesimal entry boxes to decimal values
decmra, decmdec = decmconvert()

# Set a parameter to prevent updates of the decimal entries from updating the sexigesimal entries, i.e. to prevent recursion
AP.updatsexc = False

# Set the decimal entry boxes
AP.ralon = decmra
AP.dclat = decmdec

# Special function to update the degree part of the declination sexigesimal box. This is formally a real number so it can have 
# negative values, but we want to display it as an integer
# "% 1" returns the fractional part. By only changing the property if it's not an integer, infinite recursion is avoided
if AP.dchh % 1 != 0.0:
    AP.dchh = round(AP.dchh)
    
# Special function to restrict the RA hours to a maximum value of 23 in equatorial coordinates
if AP.coordsys == 'equatorial':
    if AP.rahh > 23 :
        AP.rahh = 23

# Re-enable decimal->sexigesimal update function
AP.updatsexc = True