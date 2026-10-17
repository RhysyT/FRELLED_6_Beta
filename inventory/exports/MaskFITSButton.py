# Create a mask command file that can be used to mask a miriad file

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

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

print('Saving selected regions as masks for miriad in MiriadMask.txt...')

# Write the basic masking commands
maskfile = open('MiriadMask.txt','w')
maskfile.write(str('in=')+str(AP.miriad_file)+'\n')
maskfile.write(str('logic=and')+'\n')
maskfile.write(str('flag=false')+'\n')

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
		
    maskfile.write(str('region=boxes(')+str(xmin)+str(',')+str(ymin)+str(',')+str(xmax)+str(',')+str(ymax)+str(')(')+str(zmin)+str(',')+str(zmax)+str(')')+'\n')
    maskfile.write(str('go')+'\n')
    
maskfile.close()

popupinfo('Created "MiriadMask.txt"', 'Done !')

print('Done !')