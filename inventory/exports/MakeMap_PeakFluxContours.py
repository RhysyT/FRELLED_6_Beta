# Creates peak flux contours of an object specified in the Analysis script. Same basic procedure as for the map-generating 
# script, except at the end when it plots contours as meshes

# Script executed by : GenerateRegionMapButton.py

import bpy
import numpy
import os
import warnings

# Custom modules
import MakeMap_File
import imp
imp.reload(MakeMap_File)    # Refresh in case any changes
from MakeMap_File import getcolour

import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import PopUpError
imp.reload(PopUpError)
from PopUpError import popup

# Suppress invalid value warnings
warnings.filterwarnings("ignore", message="invalid value")

# Get the directory where the .blend file is
blenddir = bpy.path.abspath("//")

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
DP = bpy.data.scenes['Blender Data'].develop_props


# Set the offset from the centre of the object where we want the contour mesh to be placed
offset = 0.0

# Unlike the mapping scripts, we don't need to set or create any subdirectories since nothing is created externally. We just
# need to set which layer we want the contours to be on
maplayer = 6

# Set the map layer to be visible. If we don't do this, scaling and other object parameters will be incorrect.
scn = bpy.context.scene
scnlayers = scn.layers
scnlayers[maplayer] = True         # Display the contours layer
scn.layers = scnlayers


# If we're using "selected" colour space, we need the minimum and maximum channel values of every selected region. These will
# be used to determine the colour range. Compute this here to avoid doing it for every channel of every object. 
# "Global" and "local" spaces are simpler and are computed on the fly.
# Unlike renzograms, here use the mid-channels (i.e. systemtic velocities) rather than the extreme values. This allows for a
# fuller colour range, since we're only using one position per object.
reglist = selectedregions()
if AP.map_colourspace == 'selected':
    ozpos = []
    for ob in reglist:
        # Get object coordinates
        ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(ob)
        
        # Calculate minimum and maximum channel and add to the lists (no need to account for stretching yet)
        ozpos.append(oy)
    
    # Now we can account for stretching. These will later be used in combination with global channel values    
    mincz = min(ozpos) / stretchfac
    maxcz = max(ozpos) / stretchfac    


# Get the object set in the Analysis script
thisob = bpy.data.objects[AP.regobaxes]
regionname = thisob.name

print('')
print('Creating peak flux contours of',thisob.name)

# Get the Blender coordinates of the object so we can extract a subset cube
# Unlike the case of the SDSS maps, which can be set correctly in the object creation subroutine, we need these values here
# since flux and velocity maps can't just be scaled to the original object size - they're dependent on the region of the FITS
# cube extracted
ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisob)

# Get the stretch factor and size of the cube. We'll need the size if we're using global colour space
sizex, sizey, sizez, stretchfac = getstretch('allcubesize')


# Get the x,y range. These have to be integers. Since we don't want to alter the object itself, we'll also use these values
# for positiong the map later on.
# Have to round minimum values UP and maximum values DOWN to ensure cubelet is definitely within the region
mapminx = math.ceil(ox - (osx/2.0))
mapmaxx = int(ox + (osx/2.0))
mapminy = math.ceil(oz - (osz/2.0))
mapmaxy = int(oz + (osz/2.0))

xrange = mapmaxx - mapminx
yrange = mapmaxy - mapminy

# Channel numbers can only be integers
minchannel = math.ceil((oy - (osy/2.0))/stretchfac)
maxchannel = int((oy + (osy/2.0))/stretchfac)


# Open the FITS file itself, to extract data and create the moment 1 map
FitsFile = pyfits.open(AP.analysis_fullfilename)
image = FitsFile[0].data

# Create a blank slice and use it to create the moment map. 
slice = numpy.zeros((yrange,xrange))
# Extract the maximum value along each spectra of the cubelet. Use nanmax as otherwise we may still have nans in the data, 
# which causes problems for the contour plotting		
for i in range(minchannel,maxchannel):
    slice = numpy.nanmax(image[minchannel:maxchannel,mapminy:mapmaxy,mapminx:mapmaxx],axis=0)
    
# We can now operate on the slice as a standalone array, so we can close the FITS file
FitsFile.close()


# Get the minimum and maximum values of the slice. It's helpful to report these to the user, so that if they begin by
# normalising, they'll have some absolute values they can use in the future
minslice = numpy.nanmin(slice)
maxslice = numpy.nanmax(slice)
# But these can be strongly affected by extreme outliers, so taking the 95% range may be more useful
goodminslice = numpy.nanpercentile(slice, 5.0)
goodmaxslice = numpy.nanpercentile(slice, 95.0)
                    

print('Minimum, maximum values in integrated flux map :',round(minslice,3),round(maxslice,3))
print('Warning ! Minimum and maximum can be strongly influenced by extreme outliers.')
print('5-95% range :',round(goodminslice,3), round(goodmaxslice,3))


# Additional error checking to ensure that logarithmic values are sensible. This avoid having excessive pop-up warnings when
# editing the data boxes
errorcheck = False
if AP.log_maps == True:
    if AP.cstp <= 1.0:
        print('ERROR ! When using x/Logs, the contour step must be > 1.0. Please enter a new value.')
        errorcheck = True   
        popup('For logarithmic contours the step must be > 1', "Step interval error !")
        


# GENERATE THE CONTOUR LEVELS
# If we're using actual values, the levels can be generated directly. If using normalised values, the flux map must first be
# scaled.
# Case 1 - Actual, linear values. Just use the values directly.
if errorcheck == False:
    if AP.mappingmode == 'actual' and AP.log_maps == False:    
        clevels = numpy.arange(AP.cmin,AP.cmax+AP.cstp,AP.cstp)
        
    # Case 2 - normalised, linear values. Unlike maps, when using contours, normalised refers to the fraction of the peak
    # value
    if AP.mappingmode == 'norm' and AP.log_maps == False:
        print('Treating user values as fractions of the maximum value.')
        print('Warning - this may not work well if the data has extreme outliers !')
        slicemax_corrected = maxslice*AP.cmax
        slicemin_corrected = maxslice*AP.cmin
        # Set the step so that we'll get the same number of levels as we'd expect from the original values
        slicestp_corrected = (slicemax_corrected - slicemin_corrected) / ((AP.cmax - AP.cmin)/AP.cstp)
        clevels = numpy.arange(slicemin_corrected, slicemax_corrected+slicestp_corrected, slicestp_corrected)
        
        print('Normalised data range corresponds to',slicemin_corrected,slicemax_corrected,'in actual data units')

    # Case 3 - Actual, logarithmic values (geometrical increase, factor constrained in GUI to be > 1)
    if AP.mappingmode == 'actual' and AP.log_maps == True:  
        clevels = []
        contlev = AP.cmin
        while contlev <= AP.cmax:
            clevels.append(contlev)
            contlev = contlev * AP.cstp
        
    # Case 4 - Normal, logarithmic values (geometrical increase, factor constrained in GUI to be > 1)
    if AP.mappingmode == 'norm' and AP.log_maps == True:  
        print('Treating user values as fractions of the maximum value.')
        print('Warning - this may not work well if the data has extreme outliers !')
        slicemax_corrected = maxslice*AP.cmax
        slicemin_corrected = maxslice*AP.cmin
        
        print('Normalised data range corresponds to',slicemin_corrected,slicemax_corrected,'in actual data units')
        
        clevels = []
        contlev = slicemin_corrected
        while contlev <= slicemax_corrected:
            clevels.append(contlev)
            contlev = contlev * AP.cstp
            

    print('Contour levels to plot :')
    cprintlevs = clevels
    for i in range(len(clevels)):
        cprintlevs[i] = round(clevels[i],5)
    print(cprintlevs)



    # CREATE THE CONTOUR MESHES
    # Empty lists for vertices and faces
    vertlist = []
    facelist = []
    # Index of vertex throughout the entire mesh. Needed since we'll be generating a separate vertex sequence for each contour
    k = 0   
    # We use j for the index in each indvidual contour. Unlike k, this includes values where the coordinates may be nan
    
    # Contour range shall be inclusive of end values
    for clevel in clevels:
        # Generate the contour's x,y coordinates using the skimage module
        contours = measure.find_contours(slice, clevel) 
            
        for i in range(len(contours)):
            currentcontour = contours[i]
            
            # Skip parameter set in case of nans (a problem of the skimage module)
            skip = True
            
            for j in range(len(currentcontour)):       
                x, y = currentcontour[j]
                
                # If the coords are good but j is 0, we only need to increase the vertex count and disable skipping
                if str(x) != 'nan' and str(y) != 'nan' and j == 0:
                    vertlist.append([x,y,0.0])
                    k = k + 1
                    skip = False
                    
                # If the coords are good and j is not 0, increase the vertex count and update both the vertex and face lists
                if str(x) != 'nan' and str(y) != 'nan' and j != 0:
                    vertlist.append([x,y,0.0])
                    # Provided the previous vertex had valid coordinates, we can add a face to the list
                    if skip == False:
                        facelist.append([k-1, k])
                    k = k + 1
                    skip = False
                
                # If the coords are not good, set the skip parameter so we won't form a face with this one, then move to the 
                # next vertex (without increasing the vertex count or list)
                if str(x) == 'nan' or str(y) == 'nan':
                    skip == True
                    continue
                

    # Only proceed if some vertices were actually found (contours can sometimes be empty)...
    if k ==0:
        print('No coutours found at the specified levels. Sorry !')
        
    # ... and if number of vertices won't be insanely large...
    if k >= DP.contnvert:
        print('Warning - contours would risk memory problems ! Try using a larger step or a smaller interval.')
        print('Alternatively, see the Developer tab -> Contour control panel to increase the vertex limit.')
    
    # ... if number of vertices meets both criteria, proceed    
    if (k < DP.contnvert) and (k > 0):   
        contourname = regionname.split('_Region')[0]+'_PeakFluxContours'
        
        # Delete existing contour if it exists
        if bpy.data.objects.get(contourname) is not None:
            previouscontour = bpy.data.objects[contourname]
            previouscontour.name = '*****'
            # Remove the object from all the scenes it's linked to
            for objectscene in previouscontour.users_scene:
                objectscene.objects.unlink(previouscontour)
            
        # Create the mesh to hold the contours
        me = bpy.data.meshes.new(contourname)
                    
        me.from_pydata(vertlist, [], facelist) 
        contob = bpy.data.objects.new(contourname, me)
        
        scn.objects.link(contob)
        
        # Set rotation. This is different to the rotation used for maps. Not sure why - presumably it's due to different
        # coordinate conventions
        contob.rotation_euler[0] = numpy.radians(270.0)
        contob.rotation_euler[1] = numpy.radians(270.0)
        
        # Set position. Contours always use integer values of inspected region, so position them at the lower left of the
        # object
        # First get the region coordinates
        ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisob)
        
        # Now we can use these to set the region position
        contob.location[0] = math.ceil(ox - (osx/2.0))
        contob.location[1] = (oy + osy/2.0) + offset
        contob.location[2] = math.ceil(oz - (osz/2.0))
        
        # If the contour thickness is non-zero, use the skin modifer
        if AP.cthk > 0.0:
            # Make object selected an active so we can add the skin modifier
            contob.select = True
            bpy.context.scene.objects.active = contob
            bpy.ops.object.modifier_add(type='SKIN')
            
            # Skin modifer requres a "root" vertex. We can set this in edit mode. I don't think it matters which vertex we use
            # so just take the first one
            bpy.ops.object.mode_set(mode = 'EDIT')
            me.vertices[0].select = True
            bpy.ops.object.skin_root_mark()
            bpy.ops.object.mode_set(mode = 'OBJECT')
            
            # Set the vertex radius, which controls the contour thickness
            for v in contob.data.skin_vertices[0].data:
                v.radius[:] = (AP.cthk,AP.cthk)
        
        # Set material. First check if contour material exists, and if not, create it :
        if bpy.data.materials.get(contourname) is None:
            contmat = bpy.data.materials.new(name=contourname)
            contmat.use_shadeless = True
        
        # If contour thickness is zero, we need the material to be a wireframe
        if AP.cthk == 0.0:
            print('Contours of zero thickness will be displayed as wireframes, which may not show up clearly in the 3D view.')
            contmat = bpy.data.materials[contourname]
            contmat.type = 'WIRE'
        
        # Now the material definitely exists, we can give it the user's requested colour
        if bpy.data.materials.get(contourname) is not None:
            contmat = bpy.data.materials[contourname]
            
            # If requested the special 'solid' scheme, just use a single fixed colour value regardless of colour space. This
            # is also true for 'local' colour space
            if AP.map_colours == 'solid' or AP.map_colourspace == 'local':
                contmat.diffuse_color = AP.contour_colour
            
            # If not using the solid scheme or local colour space, colour depends on the colour space chosen
            # To set the colour where we are, find the index as a fraction in the selected colour space. This is considerably
            # simpler than the procedure used for renzograms, since we'll only have one position per object
            if  AP.map_colours != 'solid' and AP.map_colourspace != 'local':
                if AP.map_colourspace == 'global':
                    # Convert local index to global channel
                    fraction = (oy/stretchfac) / float(sizez)
                    
                if AP.map_colourspace == 'selected':
                    # If multiple regions are selected then we have a meanginful range of positions
                    if maxcz != mincz:
                        fraction = ( (oy/stretchfac) - mincz) / (maxcz-mincz)
                    # If only one region was chosen then reverts to global
                    if maxcz == mincz:
                       fraction = (oy/stretchfac) / float(sizez)        
            
                # Get RGB values from the colour map using the supplied function
                contmat.diffuse_color = getcolour(fraction)
            
        # Assign the material to the contour object   
        contob.data.materials.append(contmat)
        
        # Deselect the contour object (deselect all only applies to current visible layers)
        contob.select = False
        
        # Set layers - see the import region button code !
        contlayers = [False]*20
        contlayers[6] = True
        contob.layers = contlayers   
        
        print('Done !') 
        print('')    
    
# Skin modifier notes
#https://blender.stackexchange.com/questions/1592/access-skin-modifier-radius-data