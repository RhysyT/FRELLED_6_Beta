# Imports regions from either the WCS or BlenderMask .txt files, with the _00N extension - always use the file with the
# highest number

# Script executed by : FRELLEDAnalysis.py

import bpy
import os

# This code sets the import method we want to use, based on which files are present and which one the user prefers. The actual
# import is done via the ImportRegions.py script

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props
      
# Check which files are present
BMask = os.path.isfile('BlenderMask.txt')
WMask = os.path.isfile('WCSMask.txt')


# First, list all the current mask files to find the N value we should use for importing the file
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
    bfileN = int(blastfileNpart)
    bmaskfile = 'BlenderMask_'+str(bfileN).zfill(3)+'.txt'
if len(wmaskfiles) > 0:
    wlastfile = wmaskfiles[len(bmaskfiles)-1]
    wlastfileNpart = wlastfile.split('_')[1].split('.txt')[0]
    wfileN = int(wlastfileNpart)
    wmaskfile = 'WCSMask_'+str(wfileN).zfill(3)+'.txt'

# Set the overall status of the files for import
if len(bmaskfiles) == 0:
    BMask = False
if len(bmaskfiles) != 0:
    BMask = True
if len(wmaskfiles) != 0:
    WMask = True


# Disable printing the coordinates to the terminal
AP.wcsprint = False

   
# If only BlenderMask exists, then we must import from that
if BMask == True and WMask == False:
    AP.importregionmethod = 1
    print('WCSMask file unavailable, using BlenderMask.txt file...')
    AP.maskfilename = bmaskfile
   
# If only WCSMask exists, then we must import from that
if WMask == True and BMask == False:
    AP.importregionmethod = 2
    print('BlenderMask.txt file unavailable, using WCSMask.txt file...')
    AP.maskfilename = wmaskfile

# If both files exists, default to BlenderMask (though ideally the user would get to choose)
if BMask == True and WMask == True:
    print('Both BlenderMask.txt and WCSMask.txt files found ! Defaulting to BlenderMask.')
    print('For now, rename the file you don\'t want to use.')

    AP.importregionmethod = 1
    AP.maskfilename = bmaskfile
    
                    
# If neither file exists, then we're screwed. Scream angrily at the user that the files don't exist and explain to them what's 
# needed
if BMask == False and WMask == False:
    AP.importregionmethod = 4
   
    popup('Aaargh ! Neither \'BlenderMask.txt\' nor \'WCSMask.txt\' could be found anywhere.', "No region files found !")
    
    print('No sensible mask file found ! This procedure requires either BlenderMask.txt or WCSMask.txt in the main directory.')
    print('The file format of BlenderMask.txt should be as follows :')
    print('Source name, x_pixel, channel, y_pixel, size_x_pixels, size_channels, size_y_pixels') 
    print('The file format of WCSMask.txt should be as follows :')
    print('Source name, RA (J2000, decimal degrees), Dec (J2000, decimal degrees), Velocity (km/s), Velocity width (km/s)')
    print('All variable in both files must be separated by spaces. No spaces are permitted in the source name.')
    print('Ideally, the source name should be of the format Name_00N')
    print('')


# All other methods are viable, run the import script
if AP.importregionmethod != 4 and AP.importregionmethod != -1:
    # Disable modal views
    CP.use_modal_views = False

    # Run the script
    exec(bpy.data.texts['ImportRegions.py'].as_string())
    
    # Re-enable modal views
    CP.use_modal_views = True