# Additional functionality of the Where Am I button. If the data has a good WCS and multiple objects are selected, prints the
# angular distance between each object and the cursor to the terminal

# *** UPDATE ANGULAR POSITION, GETREGCOORDS SCRIPTS TO NOTE THEY'RE CALLED HERE ***

import bpy

# Internal scripts imported as functions
import AngularSeparation
imp.reload(AngularSeparation) 
from AngularSeparation import angular_separation

import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# Disable Where Am I from printing locations to the terminal
AP.wcsprint = False


# Should be fine to use the built-in function to get selected objects, we only care about the visible ones
if CP.good_wcs == True and len(bpy.context.selected_objects) > 0:
    # Store the current cursor world coordinates. We need these both for evaluating the position and to reset them later. Get 
    # the angular values so we can evaluate these directly
    oldRA  = AP.ralon 
    oldDec = AP.dclat 
    oldVel = AP.wcvel
    
    # And the pixel positions. Restoring the cursor position directly is unreliable for some reason.
    oldXX = AP.xx
    oldYY = AP.yy
    oldZZ = AP.zz
    
    print('Angular separations from selected objects (decimal and sexigesimal degrees) :')
    
    
    # Now go through each selected object
    for thisob in bpy.context.selected_objects:
        # Get the object coordinates (we don't care about the other stuff). Note it says "getreg" but it works on all objects,
        # not just regions
        ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisob)
    
        # Get the world coordinates of the current object. First the spatial coordinates. Set the cursor to the object position.
        space.spaces[0].cursor_location[0] = ox
        space.spaces[0].cursor_location[1] = oy
        space.spaces[0].cursor_location[2] = oz
        
        # Call the WhereAmI script to update the cursor position, disabling print statements
        exec(bpy.data.texts['WhereAmI.py'].as_string())
                
        # Get the new decimal coordinates
        currRA  = AP.ralon 
        currDec = AP.dclat 
        
        # Find the angular separation in degrees
        angsep = angular_separation(currRA, currDec, oldRA, oldDec)
        
        # Convert to sexigesimal (see DecimalSexigesimal.py script)
        dfdeg = str(datetime.timedelta(hours=modf(angsep)[0]))
        fdeg = str(int(modf(angsep)[1]))+':'+dfdeg[2:]
        
        # Print the results to the terminal (decimal format to five significant figures)
        print(thisob.name, format(angsep,'.5g'), fdeg) 
               
    # Restore the old cursor position and WCS entries
    AP.ralon = oldRA
    AP.dclat = oldDec 
    AP.wcvel = oldVel
    
    # Using the GUI values is a bit less accurate than using the cursor position since these are rounded, but meh. Other
    # options would be using the cursor's actual position (may require a scene update) or calling Take Me There.
    AP.xx = oldXX 
    AP.yy = oldYY 
    AP.zz = oldZZ
    
    
# Re-enable Where Am I printing locations to the terminal
AP.wcsprint = True  