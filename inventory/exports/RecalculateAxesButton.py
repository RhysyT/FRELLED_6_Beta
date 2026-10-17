# Redraw the axes for the whole cube

# Script executed by : FRELLEDAnalysis.py

import bpy

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props

# Get a list of all currently selected objects
selectedobs = []
for ob in bpy.data.objects:
    if ob.select == True:
        selectedobs.append(ob)
# Also get the currently active object
activeob = bpy.context.scene.objects.active
# We'll restore all of these at the end

# Don't really need to write the header again, but this routine does several other essential checks to make sure it's okay to 
# proceed, as well as setting the spectral_menu correctly if the user selected "Default"
exec(bpy.data.texts['WriteHeader.py'].as_string())

# Specify that we want to redraw the whole cube axes and not individual regions
CP.axistype = 'Cube'

# WriteHeader sets an internal parameter if something goes wrong
if CP.good_wcs == True:        
    # Unless the user explicitly requested pixels, first try and produce the axes using the specified WCS convention
    if AP.spectral_menu != 'pix':
        print('Redrawing main axes using specified spectral parameters...')
        exec(bpy.data.texts['RealAxes.py'].as_string())
    
        # If this fails for whatever reason, revert to pixel coordinates
        if CP.good_wcs == False:
            print('Error ! Reverting to pixel values...')
            exec(bpy.data.texts['FakeAxes.py'].as_string())

# If the user explicitly requested it, or something has gone wrong, use pixel coordinates instead of world coordinates        
if AP.spectral_menu == 'pix' or CP.good_wcs == False:
    if CP.good_wcs == False:
        print('Error ! Reverting to pixel values...')
    exec(bpy.data.texts['FakeAxes.py'].as_string())
    
# Deselect everything
bpy.ops.object.select_all(action='DESELECT') 

# Make no object active
bpy.context.scene.objects.active = None

# Restore the original selected objects
for ob in selectedobs:
    ob.select = True
    
# Restore the original active object
bpy.context.scene.objects.active = activeob

# Reset the failure parameter, otherwise if the user tries a different velocity convention it will insist on using pixels after
# a failure
CP.good_wcs = True            
    
print('Done !')

# This is still a bit less robust than the main code, since it doesn't check for 4-axes files