# "Resolve name" button functionality (Analysis tab)

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal script imported as function
import PopUpError
imp.reload(PopUpError)
from PopUpError import popup

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props

# Parameters to hold the coordinates and their errors. Must be set as the coordinate retrieval may fail completely but we will
# still evaluate them
coords = None
coordserror = None

# Try and actually get the coordinates. Could fail if object name unknown, servers down, no internet connection, etc.
try:
    coords = SkyCoord.from_name(AP.commonname)
except:
    print('Could not resolve name !')
    coordserror = 'Name of source not found in online databases'   
    popup(coordserror, 'Name of source not found in online databases')  
   
   
# Raise a popup error if necessary. Syntax : message, title, error icon
if coordserror is not None:
    popup(coordserror, "Couldn't find source !", 'ERROR')
    
    AP.rahh = 0
    AP.ramm = 0
    AP.rass = 0.0

    AP.dchh = 0.0
    AP.dcmm = 0
    AP.dcss = 0.0            
    

# Otherwise set the GUI values 
if coords is not None and coordserror is None: 
    # Operation depends on whether we're in Galactic or Equatorial mode. In principle could just call the toggle to switch, but
    # this has problems updating the GUI values, resulting in not updating the coordinates correctly. Better approach is to get
    # the different coordinate types directly
    # In Equatorial mode : 
    if AP.coordsys == 'equatorial': 
        # Can directly retrive sexigesimal format coordinates for the GUI. Note that use "hms" for RA and "dms" for dec !
        # Only need to set the sexigesimal entries as their update functions automatically set the decimal versions as well
        AP.rahh = coords.ra.hms[0]
        AP.ramm = coords.ra.hms[1]
        AP.rass = coords.ra.hms[2]

        AP.dchh = coords.dec.dms[0]
        AP.dcmm = coords.dec.dms[1]
        AP.dcss = coords.dec.dms[2]
        
    # In Galactic mode :
    if AP.coordsys == 'galactic':
        # Hang on, it's simpler just to set the decimal boxes - these update the sexigesimal boxes too ! Recursion is prevented
        # automatically in the update scripts themselves
        AP.ralon = coords.galactic.l.deg
        AP.dclat = coords.galactic.b.deg