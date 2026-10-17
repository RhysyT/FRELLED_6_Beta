# Export selected regions to text files that be re-imported. "BlenderMask.txt" files save the complete region size information
# while "WCSMask.txt" files only save the position and velocity width. Both only work for cuboid, non-rotated regions !

# Script executed by : FRELLEDAnalysis.py

import bpy
import os

# Internal script imported as function
import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props


# First, list all the current mask files to find the N value we should use for exporting the file
filelist = os.listdir()
bmaskfiles = []
wmaskfiles = []

for file in filelist:
    if 'BlenderMask' in file:
        bmaskfiles.append(file)
    if 'WCSMask' in file:
        wmaskfiles.append(file)

# Sort both file lists alphabetically (doesn't matter if the lists are empty)
bmaskfiles.sort()
wmaskfiles.sort()

# Set indicies for the files. These will be updated below if any existing files are found
bfileN = 0
wfileN = 0

 # Get the N from the last entry in each list. Files must be named with a _00N.txt extension
if len(bmaskfiles) > 0:   
    blastfile = bmaskfiles[len(bmaskfiles)-1]
    blastfileNpart = blastfile.split('_')[1].split('.txt')[0]
    bfileN = int(blastfileNpart)+1
if len(wmaskfiles) > 0:
    wlastfile = wmaskfiles[len(bmaskfiles)-1]
    wlastfileNpart = wlastfile.split('_')[1].split('.txt')[0]
    wfileN = int(wlastfileNpart)+1


# Data will be exported in actual pixels. This allows the user to import the regions even if the old file used stretching and
# the new display does not, or vice-versa. Therefore we need to know how much stretching to apply
stretchfac = getstretch('onlystretch')

# Disable printing the coordinates to the terminal
AP.wcsprint = False

# We also need to access the cursor
for thing in bpy.context.window.screen.areas:
    if thing.type == 'VIEW_3D':
        space = thing 

#space.spaces[0].cursor_location[0] 

# Get the current coordinate system. We'll switch to equatorial mode for the export, then switch back at the end
oldcoordsys = AP.coordsys       
AP.coordsys = 'equatorial'  

# Procedure : go through all objects, get all the regions, store them in lists. Reduce this to a list of the wire regions 
# which are currently selected
wireregons = []
allregions = getallregions()

for ob in allregions:
    if ob.name.endswith('_RegionWire') and ob.select == True:
        wireregons.append(ob)


# Print a warning to the user that they haven't done anything
if len(wireregons) == 0:
    print('No regions selected, nothing to export.')

# Only proceed if at least one region was selected
if len(wireregons) >= 1:
    
    # Create the files to hold the data. First the simple BlenderMask.txt
    bfile = open('BlenderMask_'+str(bfileN).zfill(3)+'.txt','w')
    bfile.write('#Name Xpixel Ypixel Zpixel SizeX SizeY SizeZ'+'\n')

    # Next the WCSMask.txt file
    wfile = open('WCSMask_'+str(wfileN).zfill(3)+'.txt','w')
    wfile.write('#Name, RA, Dec, Velocity, VelWidth'+'\n')    
    
    for thisob in wireregons:
        print('Exporting',thisob.name+'...')
        # Ensure scaling is positive
        thisob.scale[0] = abs(thisob.scale[0])
        thisob.scale[1] = abs(thisob.scale[1])
        thisob.scale[2] = abs(thisob.scale[2])
        
        bfile.write(thisob.name+' '+str(thisob.location[0])+' '+str(thisob.location[1]/stretchfac)+' '+str(thisob.location[2])+' '+str(thisob.scale[0])+' '+str(thisob.scale[1]/stretchfac)+' '+str(thisob.scale[2])+'\n')

        # For the WCS file, set the cursor to the object position. No need to worry about Z/Y order or stetching here - that's all 
        # handled by the WhereAmI script
        space.spaces[0].cursor_location[0] = thisob.location[0]
        space.spaces[0].cursor_location[1] = thisob.location[1]
        space.spaces[0].cursor_location[2] = thisob.location[2]
        
        # We can now use WhereAmI to find the world coordinates of the cursor, i.e. the current object
        exec(bpy.data.texts['WhereAmI.py'].as_string())
        
        # Get the decimal coordinate values
        decmra  = AP.ralon
        decmdec = AP.dclat
        
        vel = float(AP.wcvel)
        
        # To get velocity width, we need the slightly awkward step of moving the cursor to each end of the object and calling the 
        # WhereAmI script again, only retreiving the velocity
        space.spaces[0].cursor_location[1] = thisob.location[1] - (thisob.dimensions[1]/2.0)
        exec(bpy.data.texts['WhereAmI.py'].as_string())
        vstart = float(AP.wcvel)
        space.spaces[0].cursor_location[1] = thisob.location[1] + (thisob.dimensions[1]/2.0)
        exec(bpy.data.texts['WhereAmI.py'].as_string())
        vend = float(AP.wcvel)
        
        velw = abs(vend - vstart)
        
        # Now we just have to write this to a file !
        wfile.write(str(thisob.name)+' '+str(decmra)+' '+str(decmdec)+' '+str(vel)+' '+str(velw)+'\n')
              
    bfile.close()
    wfile.close()

# Restore the original coordinate system
AP.coordsys = oldcoordsys

print('Done !')