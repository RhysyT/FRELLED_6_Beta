# Calculate the total flux within a specified region of arbitrary shape. Uses a clever Blender modifier technique to convert
# a mesh to a regular grid of cubes, then fills in the gaps. Works well but imperfectly. Provides and displays the point 
# clouds so users can manually edit them afterwards if need be.

# Script executed by : FRELLEDAnalysis.py

# *** ARCHIVAL CODE, NOT USED ANYWHERE ! ***
# This has been replaced by SumFluxArbitrary, which is reliable even on very complex meshes

import bpy
import imp
import math
import sys

import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import MakeMap_File
imp.reload(MakeMap_File)
from MakeMap_File import getcolour

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import SumCorrect
imp.reload(SumCorrect)
from SumCorrect import summcorrectionfactors


# Preliminaries
# Get current scene for linking and unlinking objects
scn = bpy.context.scene
fitscn = bpy.data.scenes['FITS Data']

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Get the name of the current object
regionname = AP.regobaxes

# Get list of the selected regions
reglist = selectedregions()

# Get the beam correction factors
vres, Athat, Vgbem = summcorrectionfactors()


# Check we've only got one region selected
if len(reglist) == 0:
	print('Please select a region to analyse.')
	
if len(reglist) > 1:
	print('Cannot calculate the flux in multiple regions simulataneously ! Please only select one region at a time.')


# Subroutine to fill in the missing integer points in an array giving the outer edges of a mesh
# Input a list of vertex locations in the target mesh along any given axes, along with the name of the axis. 
# The way this works is to fill in alternating pairs of vertex values. For a closed mesh, the first pair in the list MUST
# define the interior of the mesh, then the next defines the outside, etc. 
def fillline(vertloc, axis, x, y, z):
    global x_newverts, y_newverts, z_newverts
    firstpoint = [vertloc[0]]
    secondpoint = []
    nbreaks = 0

    i = 0

    # Since the while loop is evaluated at the start, and we increase i immediately, this will mean everything is checked
    # through i == len(vertloc)-1 inclusive, i.e. to the very last value in the sequence
    while i < len(vertloc)-1:
        i = i + 1
        
        # If we haven't had any gaps yet, add the vertex/sequence to the first list. 
        if (nbreaks == 0):
            # We need to evaluate for several different conditions : whether we have a single or sequence of vertices, and 
            # whether we are at the start, in the middle, or at the end.
            # Don't need to handle the case of there only being a single vertex, or a single isolated vertex at the start,
            # because the first vertex is ALWAYS added to the first list by default. 
            
            # Single vertex in middle of the list :
            if i < len(vertloc)-1:
                if ((vertloc[i] - vertloc[i-1]) >= 2) and ((vertloc[i+1] - vertloc[i]) >= 2):
                    firstpoint.append(vertloc[i])
                                  
            # Vertex sequence anywhere :
            if (vertloc[i] - vertloc[i-1] == 1):
                firstpoint.append(vertloc[i])                        
            
            
        # If we have had one gap, add the vertex/sequence to the second list. Procedures largely identical to the first
        # sequence, except we must account for a the possibility of an isolated vertex at the end.
        if (nbreaks == 1):
            # Single vertex in middle of the list :
            if i < len(vertloc)-1:
                if ((vertloc[i] - vertloc[i-1]) >= 2) and ((vertloc[i+1] - vertloc[i]) >= 2):
                    secondpoint.append(vertloc[i]) 
            
            # Single vertex at the end of the list :
            if i == len(vertloc)-1:
                if vertloc[i] - vertloc[i-1] >= 2:
                    secondpoint.append(vertloc[i])                        
            
            # Vertex sequence anywhere :
            if (vertloc[i] - vertloc[i-1] == 1):
                secondpoint.append(vertloc[i])                    
         
        
        # We now need to evaluate if we've reached a break. This will happen if :
        # 1) We have an isolated vertex at any location
        # 2) The positions of consecutive vertices differ by 2 or more
        # Breaks are evaluated only after adding to the sequence, to avoid confusing different sequences together.
        # We have a special condition to check if we're at the end of the whole list, since this ALWAYS counts as a gap.
        # Therefore the other conditions are only isolated at lower index numbers.
        
        # Consecutive vertex locations have a gap (this works for isolated vertices too) :
        if i < len(vertloc)-1:
            if (vertloc[i] - vertloc[i-1]) >= 2:
                nbreaks = nbreaks + 1
        
        # End of the list has been reached :
        if i == len(vertloc)-1:
            nbreaks = nbreaks + 1
            if nbreaks == 1:
                nbreaks = 2                                          

        # For the special case of only two vertices present in entire input array, we can trivially predefine the lists :
        if len(vertloc) == 2:
            firstpoint =  [vertloc[0]]
            secondpoint = [vertloc[1]]
            nbreaks = 2

         
        # If we've reached the end of the second sequence, we can now fill in the values, reset the lists, and then we
        # continue through the main while loop.
        # Note that unless there are no vertices present at all, in which case nothing needs to be done, there should ALWAYS
        # be two breaks, since the end of the vertex list is always counted as a break. So we are always guaranteed to get a 
        # firstpoint list.
        if nbreaks == 2:   
            # Could have the end of a mesh which is effectively flat, so there will only be only one list of vertices. In this
            # case, just add those to the points list.  
            if secondpoint == []:
                for j in range(min(firstpoint),max(firstpoint)+1):
                    if axis == 'x':
                        x_newverts[j,y,z] = 1
                    if axis == 'y':
                        y_newverts[x,j,z] = 1  
                    if axis == 'z':
                        z_newverts[x,y,j] = 1                                                
            
            # Most of the time we should have two lists 
            # *** CAN PROBABLY REMOVE TRY..EXCEPT LOOP ***
            if secondpoint != []:    
                try:
                    for j in range(min(firstpoint),max(secondpoint)+1):
                        if axis == 'x':
                            x_newverts[j,y,z] = 1
                        if axis == 'y':
                            y_newverts[x,j,z] = 1  
                        if axis == 'z':
                            z_newverts[x,y,j] = 1                         
                        
                except:
                    print('Problem ! First and second vertex sequences :')
                    print(firstpoint)
                    print(secondpoint)
                    print('Complete vertex sequence :')
                    print(vertloc)
                    print('YZ coords of sequence :',y,z)
            
            # At the end of a sequence, the vertex is at a break position, i.e. the start of the next filled sequence, so
            # reset the first list to the current vertex. Empty the second list - we still need to go through the vertices to
            # find where the new first sequence ends.
            firstpoint = [vertloc[i]]
            secondpoint = []
            nbreaks = 0
            # Advance one extra compared to usual, so we start from the next index in the sequence - if we start from the
            # current one, we will always get a break
            i = i + 1

	
# If we do, we can proceed
if len(reglist) == 1:
    # 1) PRELIMINARIES - REMOVING EXISTING MESHES, DUPLICATE OBJECTS, CHANGE SCENE
    # Enable the view of the point clouds
    AP.show_points = True
    
    # Get the FITS data
    FitsFile = pyfits.open(bpy.data.scenes['Blender Data'].analysis_props.analysis_fullfilename)
    image = FitsFile[0].data

    # Get the original region object. We only need this to create a duplicate so we can make alterations safely.	
    region = reglist[0]
	
    # Get the name prefix, we'll use this to set the name of the point cloud object later on
    regname = region.name.split('_Region')[0]
    
    # Set name for the point cloud object
    pointname = regname+'_PointCloud'

    # Delete existing point cloud, if it exists
    OldPointOb = bpy.data.objects.get(pointname)
    if OldPointOb is not None:
        OldPointOb.name = '*****'
        try:
            scn.objects.unlink(OldPointOb)
        except:
            pass

    # Link the object to the FITS Data scene
    fitscn.objects.link(region)
	
    # Get the pre-supplied object containing the special modifier. The modifer is quite complex, so the easiest way to apply
    # it to a target object is to duplicate it and join the two objects together.
    # This object will be made invisible and unselectable and on layer 20, so there's very little chance the user will ever
    # delete it.
    original_specialcubesob = bpy.data.objects['SpecialCubes']
    # IN FUTURE, SCRIPT THE MODIFIER CREATION TO MAKE THIS EVEN MORE ROBUST
	
    # Link this object to the FITS Data scene as well
    fitscn.objects.link(original_specialcubesob)
	
    # Change to the FITS Data scene, this will make the script faster to operate
    bpy.context.screen.scene = fitscn
    
    # We need to make sure all layers are visible in this scene, otherwise bpy.context.selected_objects does not work properly
    fitscn.layers = [True]*20 


    # Duplicate the modifer target object, so that we don't lose our original empty mesh object
    # First deselect everything :
    bpy.ops.object.select_all(action='DESELECT')
    # Select and duplicate the modifier object (first make selectable just to be on the safe side):
    original_specialcubesob.hide_select = False
    original_specialcubesob.hide = False
    original_specialcubesob.select = True
    bpy.ops.object.duplicate()
    # Duplicate is automatically selected and everything else deslected
    dupob = bpy.context.selected_objects[0]
    dupob.name = 'NewSpecialCubes'
    specialcubesob = dupob
	
    # Re-hide and make unselectable the original modifier object, so it doesn't get accidentally deleted
    original_specialcubesob.hide_select = True
    original_specialcubesob.hide = True

    # Repeat this for the target object. We want to preserve the original region as well as having the point cloud, so we'll
    # work on the duplicate object for the rest of this script
    bpy.ops.object.select_all(action='DESELECT')
    region.select = True
    bpy.ops.object.duplicate()
    dupob = bpy.context.selected_objects[0]
    dupob.name = region.name+'_New'
    targetobj = dupob
	
    # Put the objects on the point cloud holding layer
    pointlayers = [False]*20
    pointlayers[17] = True
    specialcubesob.layers = pointlayers
    targetobj.layers = pointlayers
	

    #2) ADJUST TARGET MESH - CORRECT FOR STRETCHING, APPLY MODIFIER TO CONVERT TO CUBES
    # First we need to apply rotation to the object. Since we're using a duplicate, the original will be unaffected. We need
    # to do this otherwise it's impossible to easily set the global scale.
    bpy.ops.object.select_all(action='DESELECT')
    targetobj.select = True
    bpy.ops.object.transform_apply(rotation = True)

    # Get the stretch factor (and size of the cube, but that's not needed here)
    sizex, sizey, sizez, stretchfac = getstretch('allcubesize')
    
    # Join the target to the modifer object to make our initial outer surface grid of points.
    # Make the modifier object the active object and select it :
    bpy.context.scene.objects.active = specialcubesob
    specialcubesob.select = True
    # The target object is already selected so now we can join the two 
    bpy.ops.object.join()  

    # This joined object becomes are target object. Recall that we operated on duplicates, so the originals still exist
    targetobj = bpy.context.selected_objects[0]
    targetobj.name = '*****'    # Gets unlinked at end, name not important except to prevent conflicts
    targetmesh = targetobj.data
    
    # We need to account for the cube display being stretched. The easiest way to do that is to move the object's origin to
    # the global origin. That way, we only need to scale the object along the global Y-axis and don't need to alter location
    # or anything else.
    # Save current cursor location
    cursor_location = bpy.context.scene.cursor_location 
    # Set cursor to global origin
    bpy.context.scene.cursor_location = Vector((0.0,0.0,0.0))
    # Set the object's origin to the new cursor location
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    # Restore cursor location
    bpy.context.scene.cursor_location = cursor_location
    
    # Now we can de-stretch so the object spans the true FITS coordinates
    targetobj.scale[1] = targetobj.scale[1] / stretchfac

    # At last we can apply the modifier
    bpy.ops.object.modifier_apply(modifier='RM')


    # 3) ROUND VERTEX POSITIONS TO EXACT INTEGER VALUES, THEN CREATE ARRAY WHERE VERTEX POSITION IS ARRAY INDEX
    # Need this to convert vertex coordinates (default local) to global coordinates
    matrix = targetobj.matrix_world

    # Get the size of the mesh from the vertex data
    # Set the first vertex coordinates as a reference, then check all others to see if they are less or not
    globvertcoord = targetobj.matrix_world * targetobj.data.vertices[0].co
    minx = globvertcoord.x
    miny = globvertcoord.y
    minz = globvertcoord.z
    # We need the minimum position to translate the vertices to integer coordinates. We'll also need the maximum positions to
    # set an array to hold the vertices :
    maxx = globvertcoord.x
    maxy = globvertcoord.y
    maxz = globvertcoord.z

    for i in range(len(targetmesh.vertices[:])):
        globvertcoord = targetobj.matrix_world * targetobj.data.vertices[i].co
        
        if globvertcoord.x < minx:
            minx = globvertcoord.x
        if globvertcoord.x > maxx:
            maxx = globvertcoord.x		
    	
        if globvertcoord.y < miny:
            miny = globvertcoord.y
        if globvertcoord.y > maxy:
            maxy = globvertcoord.y		
    		
        if globvertcoord.z < minz:
            minz = globvertcoord.z
        if globvertcoord.z > maxz:
            maxz = globvertcoord.z

    # ***
    # Warn the user if mesh is very large (DO TESTS TO DETERMINE APPROPRIATE THRESHOLDS)
    # if (maxx-minx)*(maxy-miny)*(maxz-minz) > 1E6 ?...
    # Maybe even put in a hard safety limit to prevent crashes 
    # ***
    

    # Now round each position to the nearest integer. By using integers, we can guarantee exactly where a vertex should be.
    # With the Remesh modifier, this effectively ensures that we will always encounter pairs of vertices along each axis
    # (but see below for details of the technique used).
    for i in range(len(targetmesh.vertices[:])):
        globvertcoord = targetobj.matrix_world * targetobj.data.vertices[i].co
        globvertcoord.x = round(globvertcoord.x)
        globvertcoord.y = round(globvertcoord.y)
        globvertcoord.z = round(globvertcoord.z)
        targetobj.data.vertices[i].co = matrix.inverted() * globvertcoord

    	
    # Next we need arrays where the vertex locations are directly given by the array index. This makes it easy to check if a
    # vertex is present at a given position, without having to check the position of each vertex.
    xdim = round(maxx-minx)+1
    ydim = round(maxy-miny)+1
    zdim = round(maxz-minz)+1

    # Make the array just slightly larger than necessary because of the way Python counts. Make it an integer array so that
    # later evaluation can be perfect (FITS files are in pixels, which are integers).
    # This first array will hold all the original vertex coordinates.
    vertarray = numpy.zeros((xdim+1, ydim+1, zdim+1), dtype=int)

    # Second array to hold the new values. Altering the values in place in the vert array would risk confusing things. This
    # array will be used for determining where we add the missing points. 
    # Use three arrays, as we will search along different axes and multiply the results at the end. This means we need
    # agreement along three directions, which should work for all but the most complex meshes.
    x_newverts = numpy.zeros((xdim+1, ydim+1, zdim+1), dtype=int)
    y_newverts = numpy.zeros((xdim+1, ydim+1, zdim+1), dtype=int)
    z_newverts = numpy.zeros((xdim+1, ydim+1, zdim+1), dtype=int)


    # We should now be able to set the array values directly using the global positions (accounting for offset). By default,
    # all empty values will be zero
    for i in range(len(targetmesh.vertices[:])):
        globvertcoord = targetobj.matrix_world * targetobj.data.vertices[i].co
        xindex = round(globvertcoord.x - minx)
        yindex = round(globvertcoord.y - miny)
        zindex = round(globvertcoord.z - minz)
    	
        vertarray[xindex, yindex, zindex] = 1 
        
    
    # 4) FILL IN THE MISSING INTEGER POINTS BY CALLING THE FILLLINE ROUTINE FOR EACH PIXEL COLUMN
    # (It might be possible to do this in a more efficient way than going through every possible vertex position. We already
    # know where the vertices are, so we should be able to iterate through them directly instead. Could also use the where
    # function, but be careful in using this in 3D.)  
    print('Creating point cloud...')
    for x in range(xdim):
        # Only bother printing progress if mesh is large
        if (xdim > 50) or (ydim > 50) or (zdim > 50):
            sys.stdout.write('\r')
            sys.stdout.write('Calculating line '+str(x)+' of '+str(xdim))
            sys.stdout.flush()
        for y in range(ydim):
            for z in range(zdim):
                if vertarray[x, y, z] == 1:
                    # FIRST DO THE X-DIRECTION
    				# Extract a list of the vertex status (0 = absent, 1 = present) along the x-axis at the current vertex
                    # position
                    vertsalongx = vertarray[:, y, z]
    				
    				# Get the indexes of the locations where vertices are present
    				# "Where" function returns a tuple, so get the 0th value to get the array itself
                    vertloc = numpy.where(vertsalongx == 1)[0]
                    fillline(vertloc, 'x', x, y, z)
                    
                    # Now the y direction
                    vertsalongy = vertarray[x, :, z]
                    vertloc = numpy.where(vertsalongy == 1)[0]
                    fillline(vertloc, 'y', x, y, z)	
                    
                    # And the z direction
                    vertsalongz = vertarray[x, y, :]
                    vertloc = numpy.where(vertsalongz == 1)[0]
                    fillline(vertloc, 'z', x, y, z)	                			


    # Multiply the three arrays element-wise to give an array of vertices found by all three searches. Should never have false
    # negatives by this method so this should give a fairly (but not perfectly) robust result - might still get some false
    # positives, but only for very complex meshes
    newverts = numpy.multiply(x_newverts, y_newverts)
    newverts = numpy.multiply(newverts, z_newverts) 
    
    # Save this to a text file, so the user can access the data elsewhere if they need it. This gets a bit ugly since the
    # native array format is image[z, y, x] (which is already confusing and silly) and we have switched the z and y axes in
    # Blender. The result is that we get the flux at position y, z, x
    print('')
    print('Saving to file...')
    PointCloudFile = open(pointname+'.txt','w')
    PointCloudFile.write('#X Y Z Status Flux'+'\n')
    rawsum = 0.0
    for x in range(xdim):
        for y in range(ydim):
            for z in range(zdim):
                flux = numpy.nan
                if newverts[x,y,z] == 1:
                    try:
                        flux = image[y+int(miny), z+int(minz), x+int(minx)]
                        rawsum = rawsum + flux
                    except:
                        flux = numpy.nan
                PointCloudFile.write(str(x+int(minx))+' '+str(z+int(minz))+' '+str(y+int(miny))+' '+str(newverts[x,y,z])+' '+str(flux)+'\n')
    			
    PointCloudFile.close()
    
    
    # 5) CREATE THE POINT CLOUD VERTEX MESH
    # Create a new mesh
    print('Displaying point cloud...')
    me = bpy.data.meshes.new(pointname)

    # Create a list of vertices
    verts = []

    for x in range(xdim):
        for y in range(ydim):
            for z in range(zdim):
                status = newverts[x,y,z]
                if status == 1:
                    verts.append((float(x)+minx+0.5, float(y)+miny+0.5, float(z)+minz+0.5))
            
    # Create the mesh. Syntax is verts list, edge list, face list        
    me.from_pydata(verts, [], [])
      
    # Create the object
    ob = bpy.data.objects.new(pointname, me)

    # Link directly to the original scene
    scn.objects.link(ob)
    
    # Unlink target object, original region, and master SpecialCubes object from FitsData
    fitscn.objects.unlink(targetobj)
    fitscn.objects.unlink(region)
    fitscn.objects.unlink(original_specialcubesob)

    # Change back to original scene
    bpy.context.screen.scene = scn
    
    # Stretch the mesh back to the display coordinates
    ob.scale[1] = ob.scale[1] * stretchfac

    # Reselect the original region
    bpy.ops.object.select_all(action='DESELECT')
    region.select = True
    
    FitsFile.close()
    
    
    # 6) Print the statistics to the screen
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
    print('Full pixel-by-pixel information has been written to',pointname+'.txt')