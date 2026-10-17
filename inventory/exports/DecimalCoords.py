# Convert the GUI sexigesimal coordinates into decimal values

# Script imported as function(s) in FRELLEDAnalysis.py; ImportRegions.py; MakeMap_SDSS.py; SexigesimalDecimal.py; 
# TakeMeThere.py

import bpy

def decmconvert():
    AP = bpy.data.scenes['Blender Data'].analysis_props
    
    # RA is always positive, so the decimal version is a straightforward addition of all components. Only have to correct
    # for which coordiate system we're using : will always be in units of time for equatorial, and degrees of arc for galactic
    if AP.coordsys == 'equatorial':
        decmra = (float(AP.rahh) + (float(AP.ramm)/60.0) + (float(AP.rass)/3600.0))*15.0
    if AP.coordsys == 'galactic':
        decmra = (float(AP.rahh) + (float(AP.ramm)/60.0) + (float(AP.rass)/3600.0))        
    
    # Declination can be positive or negative, and we have to check by seeing if there's a -ve sign in the dchh
    # component (-0.0 does not evaluate to being < 0.0, so have to evaluate as a string not a float)
    if ('-' not in str(AP.dchh)):
        decmdec= float(AP.dchh) + (float(AP.dcmm)/60.0) + float(AP.dcss)/3600.0
    if ('-'  in str(AP.dchh)):
        decmdec= float(AP.dchh) - (float(AP.dcmm)/60.0) - float(AP.dcss)/3600.0
        
    return(decmra, decmdec)