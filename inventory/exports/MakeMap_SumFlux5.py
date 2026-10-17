# Use an existing point cloud mesh to calculate the total flux. This is useful if there are any artifacts the user needs to 
# fix manually.

# Script executed by : FRELLEDAnalysis.py

import bpy
import imp

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import SumCorrect
imp.reload(SumCorrect)
from SumCorrect import summcorrectionfactors


# Get the stretch factor (and size of the cube, but that's not needed here)
sizex, sizey, sizez, stretchfac = getstretch('allcubesize')

# Get the FITS data
FitsFile = pyfits.open(bpy.data.scenes['Blender Data'].analysis_props.analysis_fullfilename)
image = FitsFile[0].data

# Get the beam correction factors
vres, Athat, Vgbem = summcorrectionfactors()


# Must be only one selected object and it must be a point cloud
cloudlist = []
for ob in bpy.data.objects: #bpy.context.selected_objects:
    if '_PointCloud' in ob.name and ob.select == True:
        cloudlist.append(ob)

if len(cloudlist) == 0:
    print('Please select a point cloud to analyse.')
	
if len(cloudlist) > 1:
    print('Too many point clouds selected ! Please select just one.')
    
if len(cloudlist) == 1:
    pointcloudob = cloudlist[0]
    
    pointcloudmesh = pointcloudob.data
    
    matrix = pointcloudob.matrix_world

    rawsum = 0.0
    
    # Save the output to a new text file so we can compare
    CorrectedFile = open(pointcloudob.name.split('.txt')[0]+'_Recalculated.txt','w')
    CorrectedFile.write('#X Y Z Flux'+'\n')
    
    for i in range(len(pointcloudmesh.vertices[:])):
        globvertcoord = pointcloudob.matrix_world * pointcloudmesh.vertices[i].co
        
        # Round to exact integer values so we can get the corresponding FITS data. Not sure how well this is going to work,
        # since we have to correct the vertices back by de-stretching them again, but it should be okay... maybe.
        x = round(globvertcoord.x)
        y = round(globvertcoord.y / stretchfac)
        z = round(globvertcoord.z)
        
        # Since we're working with global vertex coordinates, we can use these directly to measure the FITS file
        flux = image[y, z, x]
        rawsum = rawsum + flux
        
        CorrectedFile.write(str(x)+' '+str(z)+' '+str(y)+' '+str(flux)+'\n')
    
    CorrectedFile.close()    
    
    # Print the statistics to the screen
    print('')
    print('Raw sum of values = ', rawsum)	# Raw summation
    print('CORRECTED VALUES - READ THIS BEFORE USING !')
    print('Corrected values assume units of flux are Jy and velocity is in m/s.')
    print('Beam correction requires the BMAJ and BMIN parameters in the FITS header.')
    print('If in any doubt about these, do not use the corrected values !')
    print('Corrected for velocity width = ', rawsum*vres, ' Jy km/s')
    print('Corrected for tophat beam = ',(rawsum*vres)/Athat, ' Jy km/s')
    print('Corrected for gaussian beam = ',(rawsum*vres)/Vgbem, 'Jy km/s')
    print('')
    print('Full pixel-by-pixel information has been written to',pointcloudob.name.split('.txt')[0]+'_Recalculated.txt')
     
    
FitsFile.close()

# Deselect everyting
bpy.ops.object.select_all(action='DESELECT')
pointcloudob.select = False # Really make this emphatic !