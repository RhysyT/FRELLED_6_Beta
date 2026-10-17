# Generates isosurfaces for the specified region

# Script executed by : GenerateRegionMapButton.py; ScriptedAnimation.py

import bpy
import os
from math import radians
import subprocess
import sys
import numpy
from skimage import measure
from astropy.io import fits as pyfits
import warnings
import imp

import MakeMap_File
imp.reload(MakeMap_File)
from MakeMap_File import getcolour

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions
from GetRegList import unselectedregions
from GetRegList import getallregions

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

# Suppress the stupid message about invalid values
warnings.filterwarnings("ignore", message="invalid value")

# Get current scene
scn = bpy.context.scene

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

AP = bpy.data.scenes['Blender Data'].analysis_props
FP = bpy.data.scenes['Blender Data'].figures_props
CP = bpy.data.scenes['Blender Data'].custom_props
DP = bpy.data.scenes['Blender Data'].develop_props

# Possibility that the data will be stetched. If so, we need to correct the channel values found from the region, and apply 
# the stretch to the resulting meshes
stretchfac = getstretch('onlystretch')

# Possibility that some surfaces will not be plotted because of vertex threshold. This is used to determine whether a warning
# needs to be printed at the end
skipped = False
    
# Open the FITS file
fitsfile = pyfits.open(bpy.data.scenes['Blender Data'].analysis_props.analysis_fullfilename)
image = fitsfile[0].data


# Specify the surface levels to plot. For actual data values we can do this right now. For normalised values we need to
# already have the extracted cubelet, so do this later
# 1 - Actual linear values
if AP.mappingmode == 'actual' and AP.log_maps == False:
    surflevs = numpy.arange(AP.cmin, AP.cmax+AP.cstp, AP.cstp).tolist()

# 2 - Geometrical increase from actual baseline
if AP.mappingmode == 'actual' and AP.log_maps == True:
    surflevs = []
    contlev = AP.cmin
    while contlev <= AP.cmax:
        surflevs.append(contlev)
        contlev = contlev * AP.cstp
        
# Get the objects to create isosurfaces
selection = selectedregions()

# Special case of scripted animations
if FP.doisos == True:
    selection = [bpy.data.objects['WholeCube_001_RegionWire']]
    AP.show_iso = True

# Go through the objects. Get the dimensions to get the region to examine in the FITS file
for ob in selection:
    # Only operate on regions (DEPRECRATED, BUT NOT WORTH THE HASSLE OF UN-INDENTING ALL THIS LOT)
    if ob.name.endswith('_RegionWire'):
        # Remove all existing isosurfaces for this object
        regisoprefix = ob.name.split('_Region')[0]
        for obj in bpy.data.objects:
            if regisoprefix+'_isosurf' in obj.name:
                obj.name = '*****'
                # Remove the object from all the scenes it's linked to
                for objectscene in obj.users_scene:
                    objectscene.objects.unlink(obj)
                
        bpy.context.scene.update()
        
        print('Calculating isosurfaces for',ob.name)
        # Get the object dimensions
        obx = bpy.data.objects[ob.name].location[0]
        oby = bpy.data.objects[ob.name].location[1]
        obz = bpy.data.objects[ob.name].location[2]
        
        obszx = bpy.data.objects[ob.name].dimensions[0]
        obszy = bpy.data.objects[ob.name].dimensions[1]
        obszz = bpy.data.objects[ob.name].dimensions[2]
        
        obminx = obx - (obszx/2.0)
        obmaxx = obx + (obszx/2.0)
        
        obminy = (oby - (obszy/2.0))/stretchfac
        obmaxy = (oby + (obszy/2.0))/stretchfac
        
        obminz = obz - (obszz/2.0)
        obmaxz = obz + (obszz/2.0)
        
        obname = ob.name
        
        # Convert to integers. To apply the offsets, we just need the minimum values. As with other maps, we have to round the minimum
        # position values UP and the maximum values DOWN to ensure we're within the region volume.
        obminx = math.ceil(float(obminx))
        obminy = math.ceil(float(obminy))
        obminz = math.ceil(float(obminz))
        
        obmaxx = int(float(obmaxx))
        obmaxy = int(float(obmaxy))
        obmaxz = int(float(obmaxz))
        
        # Extract the data we're going to use for plotting
        cubelet = image[obminy:obmaxy,obminz:obmaxz,obminx:obmaxx]
        
        # Find the minimum and maximum (actual) data values in the region     
        mincube = numpy.nanmin(cubelet)
        maxcube = numpy.nanmax(cubelet)
        
        # If we're using normalised values, helpful to print out the actual values in the data
        if AP.mappingmode == 'norm':
            print('Minimum, maximum actual data values in the selected region :',round(mincube,5),round(maxcube,5))
            print('Beware - these values can be heavily skewed by extreme outliers. If you need to use actual flux values, use the') 
            print('"get cut" button in the Display menu to find sensible values.')
        
        print('Calculating surfaces...')
        
        # 3) Normal-linear contour levels can be specified as a simple range
        if AP.mappingmode == 'norm':
            minlev = numpy.nanmax(cubelet)*AP.cmin
            maxlev = numpy.nanmax(cubelet)*AP.cmax
            curlev = minlev 
            curcut = AP.cmin
            surflevs = [minlev]
            
            # Will also have to calculate this for each step !
            
            if AP.log_maps == False:
                while curcut < AP.cmax:
                    curcut = curcut + AP.cstp
                    curlev = numpy.nanmax(cubelet)*curcut
                    surflevs.append((curlev))
       
            # 4) Normal-log contours levels need a loop. Remember cstp is just a multiplier, not related to the actual data 
            # range, so that doesn't need to be altered at all
            if AP.log_maps == True:                    
                # In this case the step is constrained to be > 1.0 elsewhere
                while curlev < maxlev:
                    curlev = curlev * AP.cstp
                    surflevs.append((curlev))
       
       # NEED A SAFETYCHECK HERE THAT THIS WON'T CREATE TOO MANY LEVELS !
        
        # Create isosurfaces of the specified levels
        #for slevel in surflevs:
        for i in range(len(surflevs)):
            slevel = surflevs[i]
            # Round the flux level used in the name
            roundedlevel = str(round(slevel,5))
            surfobname =  obname.split('_Region')[0]+'_isosurf_'+roundedlevel
            
            # Special case. If we generate just one level, name it differently so the alpha slider update function can easily
            # identify it and alter the material
            if len(surflevs) == 1:
                surfobname =  obname.split('_Region')[0]+'_isosurf_'+roundedlevel+'_ONELEVEL'
            
            print('Flux level =',round(slevel,5))
            
            realclel = float(slevel)

            # Create the isosurface.
            #verts, faces = measure.marching_cubes_classic(image[obminy:obmaxy,obminz:obmaxz,obminx:obmaxx], realclel)

            # Alternative options are marching_cubes and marching_cubes_lewiner :
            # https://scikit-image.org/docs/dev/api/skimage.measure.html?highlight=marching_cubes
            # These methods are likely superior and return face normals and data values as well, but for backwards 
            # compatibility let's stick with the classic algorithm
            
            # 1) Classic isosurfaces for continuous data levels
            # "Lewiner" algorithm is MUCH faster and has fewer NaN issues. "Allow degenerate" refers to double vertices
            # "Values" gives the data values at that point.
            # In principle we can use "normals" to directly set the vertex normals but I'm not sure how, and it isn't 
            # necessary. We set the normals and faces here only for syntax. 
            if AP.map_type == 'iso':
                try:
                    verts, faces, normals, values = measure.marching_cubes_lewiner(image[obminy:obmaxy,obminz:obmaxz,obminx:obmaxx], level=realclel, allow_degenerate=False)
                except:
                    # If a surface cannot be computed, skip to the next flux value (just in case the next one is valid, though
                    # it probably won't be)
                    print('No surface found at current flux level ! Proceeding to next level...')
                    continue
                
            # 2) Isosurfaces from segmentation maps, e.g. as found with SoFiA. FITS file should contain the object ID of each
            # object identified, with every pixel being 0 or NaN except where and object is found
            if AP.map_type == 'iso_seg':
                try:
                    # Set the object number to the current plotting level
                    obj_id = int(round(realclel))
                    # Compare the cublet array to the object ID, returning an array of booleans. Converting to floats gives 
                    # 1.0 where true and 0.0 where false. This is needed for the actual surface fitting step below.
                    objmask = (cubelet == obj_id).astype(numpy.float32)
                
                    if numpy.nanmax(objmask) == 0:
                        print('Object', obj_id, 'not present in selected region !')
                        continue
                
                    # Since we now have an array of values set to 1.0 of everything we need plotted, using level 0.5 as the 
                    # natural boundary between 0 (no object) and 1 (pixels containing an object)
                    verts, faces, normals, values = measure.marching_cubes_lewiner(objmask, level=0.5, allow_degenerate=False)
                
                except:
                    # If a surface cannot be computed, skip to the next object. Highly unlikely that object numbers won't
                    # be continuously sequential, but you never know
                    print('No object found ! Let\'s try the next one...')
                    continue

            # Verts and faces are returned as numpy arrays. In order for Blender to process them into mesh data, we need to 
            # convert them into Python lists      
            vertlist = verts.tolist()
            facelist = faces.tolist()
            
            # If a maximum limit is enabled, and the number of vertices exceeds the threshold, skip to the next level and 
            # print a warning
            if DP.contlimit == True and len(vertlist) > DP.contnvert:
                print(len(vertlist), '>', DP.contnvert, ': No. vertices exceeds threshold ! SKIPPING !')
                skipped = True
                continue
                  
            # Set all NaN positions to be -1. Lewiner method ensures that if any coordinate is NaN, the other coordinates of 
            # that vertex will also be Nan. The classic method sets individual coordinates, so this would need to be modified.
            # These vertices need to removed for display purposes. The easiest way is to set them all to some real position 
            # that's easier to select than NaN.
            nancount = 0
            for j in range(len(vertlist)):
                if 'nan' in str(vertlist[j][0]):
                    nancount = nancount + 1
                    vertlist[j][0] = -1
                    vertlist[j][1] = -1
                    vertlist[j][2] = -1
            
            # Create a new mesh (empty)
            me = bpy.data.meshes.new(surfobname)

            # Give it vertices and faces from the lists generated by marching_cubes. Syntax is technically verts, edges, faces, 
            # but edges and faces are not striclty required
            me.from_pydata(vertlist, [], facelist)    

            # Create the object
            ob = bpy.data.objects.new(surfobname, me)
                
            # Link the object to the scene
            scn.objects.link(ob)
            
            # Correct the rotation and location (FRELLED convention is different to Pyfits standard)
            ob.rotation_euler[0] = radians(90.0)
            ob.rotation_euler[2] = radians(90.0)
            
            ob.location[0] = obminx
            ob.location[1] = obminy * stretchfac
            ob.location[2] = obminz
            
            # Not the axis we might expect, due to rotation
            ob.scale[0] = stretchfac
            
            
            # Now we need to remove the vertices at "NaN" coordinates (which we shifted to be at -1 to make things eaiser). 
            # This is more complex than it ought to be due to Blender's idiosyncracies.
            # First, make the object active. We need to do this for the proper context.
            bpy.context.scene.objects.active = ob
            
            # Now we can remove the NaNs (all vertices at -ve positions). First we need to ensure all vertices are unselected 
            # (by default, after vertices are selected after creation).
            # Blender has really strange and downright stupid behaviour when it comes to deslecting vertices in Python. You 
            # can't just specify which vertex to deselct because it doesn't deselect associated edges and faces, even if those
            # weren't selected. The solution is to use a built-in command to deslect everything in the mesh all at once, which
            # requires edit mode :
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action = 'DESELECT')
            
            # Selecting vertices works as expected, except that we have to be in object (!) mode. Bizarre but true
            bpy.ops.object.mode_set(mode="OBJECT")

            # Now get vertices to delete (all those outside the object's boundary). Unlike deselection, there's no problem 
            # with the more intuitive method of selecting specific vertices
            for j in range(0, len(me.vertices[:])):
                if me.vertices[j].co.x < 0.0:
                    me.vertices[j].select = True

            # In order to delete vertices we have to go back into edit mode
            bpy.ops.object.mode_set(mode = 'EDIT')

            # Finally we can delete all the selected vertices
            bpy.ops.mesh.delete(type='VERT')
            
            
            # Next we can recalculate normals and convert triangles to quads
            # Back to object mode, select all vertices
            bpy.ops.object.mode_set(mode = 'OBJECT')
            for j in range(0, len(me.vertices[:])):
                me.vertices[j].select = True
            
            # Back to edit mode to recalculate normals
            bpy.ops.object.mode_set(mode = 'EDIT')
            bpy.ops.mesh.normals_make_consistent(inside=False)
            # Convert tris to quads
            bpy.ops.mesh.tris_convert_to_quads()

            # And finally back to object mode for the display
            bpy.ops.object.mode_set(mode = 'OBJECT')
            
            
            # Set smooth
            ob.select = True
            bpy.ops.object.shade_smooth()
            
            
            # Use the pre-existing "X-ray" material as a template, modifying the name, colours, and alpha. This will still 
            # show up fine in untextured mode, and though it won't be perfect in textured view, it's still passable.
            xraymat = bpy.data.materials.get('X-ray')
            obmat = xraymat.copy()
            # Compute the alpha fraction based on the number of levels, scaled to give values between cthick and 1.0. This 
            # ensures that all levels will be visible
            alphafraction = ((float(i) / float(len(surflevs))) * (1.0 - AP.cthk)) + AP.cthk    
            # The colour fraction can just range between zero and one
            colourfraction = float(i) / float(len(surflevs))
            obmat.alpha = alphafraction   
            obmat.diffuse_color = getcolour(colourfraction)
            obmat.name = regisoprefix+'_IsoLevel_'+str(roundedlevel)+'_frame_'+str(bpy.context.scene.frame_current)

            # Special case - if only one flux level is generated, use the opacity value of the FITS file
            if len(surflevs) == 1:
               obmat.alpha = CP.alpha 
            
            ob.data.materials.append(obmat)
                        
            # Unselect object. Unlike other map objects, all scaling is applied by this point already, so we can just move the
            # object to its correct later straight away. But since the display toggle may not be applied instantaneously, we 
            # have to unselect it first or it will still be selected when we're finished.
            ob.select = False
            oblayers = [False]*20       
            oblayers[15] = True
            ob.layers = oblayers


# If any levels could not be plotted, print an extra warning to inform the user
if skipped == True:
    print('WARNING : some contours were not plotted because they contained too many vertices, see above.')
    print('The contour vertex limit can be increased in the Developer tab -> Contour control panel.')


# Close the FITS file to save memory
fitsfile.close()
            
print('Done !')
           
