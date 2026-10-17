# Create a command file that can be used to split a miriad file into several FITS subset files

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal scripts imported as functions
import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import SafetyCheck
imp.reload(SafetyCheck) 
from SafetyCheck import safetycheck

import PopUpError
imp.reload(PopUpError)
from PopUpError import popupinfo

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

print('Saving regions as subsets for miriad "FITS" task, in ExtractRegions.txt...')

# Open the file
fitsregfile = open('ExtractRegions.txt','w')

# Get list of all the objects to parameterise
reglist = selectedregions()

# Get the FITS size
sizex, sizey, sizez, stretchfac = getstretch('allcubesize')

for thisob in reglist:
    # Get object coordinates and dimensions
    ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisob)

    # Get pixel ranges
    xmin = int(ox - osx/2.0)
    xmax = int(ox + osx/2.0)
    ymin = int(oz - osz/2.0)
    ymax = int(oz + osz/2.0)
    zmin = int( (oy - osy/2.0)/stretchfac )
    zmax = int( (oy + osy/2.0)/stretchfac )
    
    # Ensure boundaries of file are not exceeded
    safetycheck(thisob)
      
    # Write each extraction as a separate, complete command
    fitsregfile.write(str('in=')+str(AP.miriad_file)+'\n')
    fitsregfile.write('op=xyout'+'\n')
    fitsregfile.write('out='+thisob.name.split('_Region')[0]+'.fits'+'\n')  		
    fitsregfile.write(str('region=boxes(')+str(xmin)+str(',')+str(ymin)+str(',')+str(xmax)+str(',')+str(ymax)+str(')(')+str(zmin)+str(',')+str(zmax)+str(')')+'\n')
    fitsregfile.write(str('go')+'\n')
    fitsregfile.write('\n')
    
fitsregfile.close()

popupinfo('Created "ExtractRegions.txt"', 'Done !')

print('Done !')