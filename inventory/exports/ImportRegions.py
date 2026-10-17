# Imports regions as Blender objects, either using world or pixel coordinates depending on which file exists and the user's 
# preferences

# Script executed by : ImportRegionsButton.py

import bpy
import imp

# Import internal script as a function
import DecimalCoords
imp.reload(DecimalCoords)
from DecimalCoords import decmconvert


# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Disable modal views
bpy.data.scenes['Blender Data'].custom_props.use_modal_views = False

# Get the scene we're currently viewing, so we can switch back to this at the end
currentscene = bpy.context.scene

# Change to the FITS Data scene. This makes it much faster to create the objects. We'll link the objects to the 2D and 3D 
# scenes at the end
fitscn = bpy.data.scenes['FITS Data']
bpy.context.screen.scene = fitscn


# Get the other scenes so we can link the objects afterwards
scene2d = bpy.data.scenes['2D']
scene3d = bpy.data.scenes['3D']

    
# Data will be exported in actual pixels. This allows the user to import the regions even if the old file used stretching and
# the new display does not, or vice-versa. Therefore we need to know how much stretching to apply. The getstretch routine
# accounts for the case of the data already having been loaded, so does not depend on the user setting the GUI correctly
stretchfac = getstretch('onlystretch')

# Open the file - this script is only called if a valid method and file have been chosen, so no need to check the file is 
# valid
infile = open(AP.maskfilename,'r') 


# For each object in the file, we need to check if it's using a protected term that might cause conflicts with FRELLED. This 
# is done by setting the GUI parameter, as the checkname routine is designed to work with this (not optimal but meh). First 
# get the current GUI value so we can reset it later :
originalguiname = AP.region_prefix

# List of imported regions, so we can set their layers and scenes afterwards
importedregions = []

# Get the current coordinate system. We'll switch to equatorial mode for the export, then switch back at the end
oldcoordsys = AP.coordsys
AP.coordsys = 'equatorial'


# Sexigesimal conversion routine. Remember, have to give it positive values, so negative values must be corrected afterwards
def sexconv(deg):
    global datetime, modf
    # Convert using datetime module to sexigesmial format. Only use the fractional part, since the module is designed for time
    # and will return values in days if the "hours" are over 24.
    dfdeg = str(datetime.timedelta(hours=modf(deg)[0]))
    
    # All we need to do is replace the first part of the value with the integer from the orignal. Since we gave a fractional 
    # value above, the format will always be identical (0:XX:XX). This means we can split the string by character position.
    fdeg = str(int(modf(deg)[1]))+':'+dfdeg[2:]
    
    return fdeg


for line in infile:
    # Skip headers and comments
    if '#' in line:
        continue
    
    # Otherwise read the lines
    # Not quite backwards-compatible with original FRELLED. New regions are named Prefix_XXX_Region. User will have to account
    # for this when importing old files
    # BenderMask contains the object parameters directly, no need to alter anything
    if AP.importregionmethod == 1:
        name, x, y, z, sx, sy, sz = line.split()
        
        # Ensure the new naming convention is used
        if '_Region' not in name:
            name = name+'_RegionWire'
            

    # WCSMask provides more limited information, so we'll need to set the object parameters before proceeding    
    if AP.importregionmethod == 2:
        name, ra, dec, vel, velw = line.split()
        
        # Ensure the new naming convention is used
        if '_Region' not in name:
            name = name+'_RegionWire'

        # Get the current cursor position and navigation button values so we can reset them at the end
        # First the 3D cursor postion    
        for thing in bpy.context.window.screen.areas:
            if thing.type == 'VIEW_3D':
                space = thing 
        cpos = space.spaces[0].cursor_location
        oldcursorx = cpos[0]
        oldcursory = cpos[1]
        oldcursorz = cpos[2]
        
        # Next the WCS
        oldrahh = AP.rahh
        oldramm = AP.ramm
        oldrass = AP.rass
        olddchh = AP.dchh
        olddcmm = AP.dcmm
        olddcss = AP.dcss
        
        # Finally the pixel position in the GUI
        oldpx = AP.xx
        oldpy = AP.yy
        oldpz = AP.zz
        
        
        # Set the coordinates we need in the GUI
        # We can set the velocity in the GUI directly
        AP.wcvel = float(vel)
        
        # Convert the RA and Dec to sexigesimal, set the navigation buttons. This is a bit inefficient, but we need to do this
        # to use the TakeMeThere script, which accounts for the user's choice of spectral axis
        sra = sexconv(float(ra)/15.0)
        # The conversion module has to use positive values - we'll apply the appropriate correction below
        sdc = sexconv(abs(float(dec)))
               
        dcH = float(sdc.split(':')[0])
        # If the original coordinate was negative, make the first declination coordinate negative
        if float(dec) < 0.0:
            dcH = -dcH

        # Set the GUI
        AP.rahh = int(sra.split(':')[0])
        AP.ramm = int(sra.split(':')[1])
        AP.rass = float(sra.split(':')[2])

        AP.dchh = float(dcH)
        AP.dcmm = int(sdc.split(':')[1])
        AP.dcss = float(sdc.split(':')[2])


        # Call the TakeMeThere command to set the cursor position
        exec(bpy.data.texts['TakeMeThere.py'].as_string())
      
            
        # At last we can get the x, y, z coordinates we need to feed to the script ! 
        x = space.spaces[0].cursor_location[0]
        y = space.spaces[0].cursor_location[1]
        z = space.spaces[0].cursor_location[2]
        
        
        # Since we're using world coordinates, reset the stretch factor - we already have the correct Blender pixel coords,
        # they don't need to be altered
        stretchfac = 1.0

        # Set the spatial size to be a fixed value of 5 pixels
        sx = 5
        sz = 5
        
        # To get the velocity width, set the GUI velocity to the extremes, find the cursor values, and use these to set the
        # Blender size. No need to alter the spatial coordinates for this
        AP.wcvel = float(vel) - (float(velw)/2.0)        
        exec(bpy.data.texts['TakeMeThere.py'].as_string())
        y1 = space.spaces[0].cursor_location[1]
        AP.wcvel = float(vel) + (float(velw)/2.0)
        exec(bpy.data.texts['TakeMeThere.py'].as_string())
        y2 = space.spaces[0].cursor_location[1]
        
        sy = abs(y1 - y2)

        
        # Reset the GUI and cursor values
        AP.rahh = oldrahh
        AP.ramm = oldramm
        AP.rass = oldrass
        AP.dchh = olddchh
        AP.dcmm = olddcmm
        AP.dcss = olddcss
        AP.xx = oldpx
        AP.yy = oldpy
        AP.zz = oldpz
        # GUI pixel values have update functions. To avoid these, set the cursor position afterwards
        space.spaces[0].cursor_location[0] = oldcursorx
        space.spaces[0].cursor_location[1] = oldcursory
        space.spaces[0].cursor_location[2] = oldcursorz
    
    
    # We've now got all the parameters we need of the region we're going to create, either directly from the BlenderMask file, or from
    # sensible presets for the WCS case. Now we do the actual import    
            
    # Skip objects which already exist in the Blender file in order to prevent overwrites
    # We've already ensured that the name will always have the correct format, so no need to additionally check for _Region
    if bpy.data.objects.get(name) is not None:
        print(name, 'already exists, skipping...')
       
    if bpy.data.objects.get(name) is None:
        # Check the names are valid. Set the GUI to use the input prefix :
        AP.region_prefix = name
        # Run the check : 
        nameokay = checkname('import')
        if nameokay == False:
            print('Skipping',AP.region_prefix,'...')
            continue
                
                
        print('Importing',name)
        
        # Add the region object - automatically deselects everything else and selects the new object
        bpy.ops.mesh.primitive_cube_add()
        
        # The newly-created object will be selected by default
        thisob = bpy.context.selected_objects[0]

		# Add it to the list
        importedregions.append(thisob)
        
        # Do a basic accounting for the new naming syntax
        if '_' not in name:
            print('ERROR ! Namining syntax MUST be of the form Name_XXX_Region, skipping...')
            continue
        if '_Region' not in name:
            name = name+'_RegionWire'
        
        # Otherwise we can just set the name    
        thisob.name = name
        
        # Give it scale and dimensions of 1.0. First scale it down :
        thisob.scale[0] = 0.5
        thisob.scale[1] = 0.5
        thisob.scale[2] = 0.5

        # Now apply this new scale, i.e. set it to be 1.0 without changing the dimensions
        bpy.ops.object.transform_apply(scale = True)
        
        # Set location
        thisob.location[0] = float(x)
        thisob.location[1] = float(y)*stretchfac
        thisob.location[2] = float(z)
        
        # Set size
        thisob.scale[0] = float(sx)
        thisob.scale[1] = float(sy)*stretchfac
        thisob.scale[2] = float(sz)

        # Give it a shadeless wire material, so it won't obscure view when rendering)
        obmat = bpy.data.materials.new(name=thisob.name)
        obmat.use_shadeless = True
        obmat.type = 'WIRE'
        obmat.diffuse_color = AP.region_colour          
        thisob.data.materials.append(obmat)
        
        # Make it a shown as a wireframe object in the 3D view
        thisob.draw_type = 'WIRE'
        thisob.show_x_ray = True
        
        # Duplicate object, storing the original so we can ensure it's selected afterwards
        bpy.ops.object.select_all(action='DESELECT')
        thisob.select = True
        bpy.ops.object.duplicate()
        oldob = thisob
        
        
        # The duplicate object is used as the solid version
        thisob = bpy.context.selected_objects[0]
        thisob.name = thisob.name.split('Wire')[0]+'Solid'
        # Add it to the list of regions so it will get linked to the correct scenes at the end, along with the wireframe 
        # version
        importedregions.append(thisob)
        # Set its draw type
        thisob.draw_type = 'SOLID'
        thisob.show_x_ray = False
        # Parent it to the wireframe (old) object - user will only interact with the wireframe version
        thisob.parent = oldob
        # Matrix inversion so that the duplicate object keeps its position
        thisob.matrix_parent_inverse = oldob.matrix_world.inverted()
        
        # Make the solid object unselectable and unselected. Make the wireframe object active and selected    
        oldob.select = True
        bpy.context.scene.objects.active = oldob
        thisob.select = False
        thisob.hide_select = True 

# Close the file
infile.close()


# Restore the original GUI name prefix
AP.region_prefix = originalguiname

# Iterate through list of imported objects,  set their layers and scenes
layerlist = [False]*20
layerlist[4] = True

for ob in importedregions:
	ob.layers = layerlist
	scene2d.objects.link(ob)
	scene3d.objects.link(ob)
	fitscn.objects.unlink(ob)
        
# Go back to the original scene
bpy.context.screen.scene = currentscene

# Re-enable modal views
bpy.data.scenes['Blender Data'].custom_props.use_modal_views = True

# Restore the original coordinate system
AP.coordsys = oldcoordsys

print('Done !')