# Converts values in the decimal degree boxes to sexigesimal boxes (Analysis tab, Navigation panel)

# Script executed by : FRELLEDAnalysis.py

import bpy

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props


# Convert decimial to sexigesimal values
def sexconv(deg):
    global datetime, modf
    # Convert using datetime module to sexigesmial format. Only use the fractional part, since the module is designed for time
    # and will return values in days if the "hours" are over 24.
    dfdeg = str(datetime.timedelta(hours=modf(deg)[0]))
    
    # All we need to do is replace the first part of the value with the integer from the orignal. Since we gave a fractional 
    # value above, the format will always be identical (0:XX:XX). This means we can split the string by character position.
    fdeg = str(int(modf(deg)[1]))+':'+dfdeg[2:]
    
    return fdeg


# Only proceed if allowed (prevents recursion with the function to convert sexigesimal to decimal)
if AP.updatsexc == True:    
    # First convert to sexigesimal format
    # If we're displaying equatorial coordinates, the sexigesimal values will use units of time, not arc
    if AP.coordsys == 'equatorial':
        ra = sexconv(AP.ralon/15.0)
    if AP.coordsys == 'galactic':
        ra = sexconv(AP.ralon)
    # Note : it doesn't matter here what the units of the data are, only the scheme used for display matters
        
    # Declination can be negative. Easiest solution is to operate on the positive version and convert back to negative later
    dc = sexconv(abs(AP.dclat))

    # Now we can set the GUI values for the individual component boxes
    raH = int(ra.split(':')[0])
    raM = int(ra.split(':')[1])
    raS = float(ra.split(':')[2])
    
    dcH = float(dc.split(':')[0])
    # If the original (converted decimal) coordinate is negative, make the first declination component negative
    # Note that we cannot compare with wy here, as the original coordinate system may be different from the displayed version -
    # so the original position might be positive
    # (Well we don't have access to wy here anyway, but this is worth remembering even so !)
    if AP.dclat < 0.0:
        dcH = -dcH
    dcM = int(dc.split(':')[1])
    dcS = float(dc.split(':')[2])

    AP.rahh = raH
    AP.ramm = raM
    AP.rass = raS
    
    AP.dchh = float(dcH)
    AP.dcmm = dcM
    AP.dcss = dcS