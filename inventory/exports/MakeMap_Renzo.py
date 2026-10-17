# Plot renzograms of the extracted sub-cube. Basic procedure is similar to contours. Simpler in that we only plot a single 
# contour level per channel, so logarithmic option is ignored. Slight complexity introduced as we need to give each contour a
# different colour.

# Script executed by : GenerateRegionMapButton.py

import bpy
import imp
import sys
import numpy
import PIL
import warnings

import GetObjectCoords
imp.reload(GetObjectCoords) 
from GetObjectCoords import getregcoordsize

import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import MakeMap_File
imp.reload(MakeMap_File)
from MakeMap_File import getcolour
from MakeMap_File import makecolourimage

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

# Suppress the stupid message about not parsing data value
warnings.filterwarnings("ignore", message="Could not parse unit")

# Get the directory where the .blend file is
blenddir = bpy.path.abspath("//")

# Make the directory to hold the colour bar image, if it doesn't exist
if os.path.isdir('VelocityMaps') == False:
    os.mkdir('VelocityMaps')          

# Get the desired display scene from the viewmode parameter
final_scene = bpy.data.scenes[bpy.data.scenes['Blender Data'].custom_props.viewmode]

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props
DP = bpy.data.scenes['Blender Data'].develop_props

# Disable modal views
CP.use_modal_views = False

# Get the name of the current object
regionname = AP.regobaxes

# Get list of the selected regions
reglist = selectedregions()

# Get the region object itseelf
region = bpy.data.objects[regionname]


# Change to the 'FITS Data' scene. This is where the objects will be created. We will change back to the original scene at 
# the end. Note we have to do this AFTER checking which regions are selected, as we can't get the region selection state from
# a different scene.
bpy.context.screen.scene = bpy.data.scenes['FITS Data']
scn = bpy.context.scene

print('Generating renzogram for',regionname,'...')

# First extract the section of the FITS file we need
# Open the FITS file and get the image data
FitsFile = pyfits.open(bpy.data.scenes['Blender Data'].analysis_props.analysis_fullfilename)
image = FitsFile[0].data
FitsFile.close()


# Get the object coordinates and size
ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(region)

# Get the stretch factor and size of the cube. We'll need the size if we're using global colour space
sizex, sizey, sizez, stretchfac = getstretch('allcubesize')
    
# Get the x,y range. These have to be integers. Since we don't want to alter the object itself, we'll also use these values
# for  positiong the map later on.
# Need to round lowest values UP, otherwise will be extracting a cubelet that extends outside the region
mapminx = math.ceil(ox - (osx/2.0))
mapminy = math.ceil(oz - (osz/2.0))
# Highest values rounded down to stay within the region
mapmaxx = int(ox + (osx/2.0))
mapmaxy = int(oz + (osz/2.0))
    
xrange = mapmaxx - mapminx
yrange = mapmaxy - mapminy
    
# Channel numbers (for velocity maps) can only be integers, again rounding the lowest value up and the highest value down
minchannel = math.ceil((oy - (osy/2.0))/stretchfac)
maxchannel = int((oy + (osy/2.0))/stretchfac)


# We can now get the region of the image data we want to plot
subcube = image[minchannel:maxchannel,mapminy:mapmaxy,mapminx:mapmaxx]

	
# 1) CREATE THE CONTOURS	
# Now we can process the sub cube to plot the contours   
# Get currently selected objects
currentselection = bpy.context.selected_objects
# Deselect everything so we can use the bpy.ops operators. We'll reselect everything when we're done
bpy.ops.object.select_all(action='DESELECT')

# If we're using "selected" colour space, we need the minimum and maximum channel values of every selected region. These will
# be used to determine the colour range. Compute this here to avoid doing it for every channel of every object. 
# "Global" and "local" spaces are simpler and are computed on the fly.
if AP.map_colourspace == 'selected':
    minoz = []
    maxoz = []
    for ob in reglist:
        # Get object coordinates
        ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(ob)
        
        # Calculate minimum and maximum channel and add to the lists (no need to account for stretching yet)
        minlz = oy - osy/2.0
        maxlz = oy + osy/2.0
        minoz.append(minlz)
        maxoz.append(maxlz)
    
    # For the colour bar, get the minimum of minimums and maximum of maximums without stretching
    cr_min = min(minoz)
    cr_max = max(maxoz)
    
    # For the actual colours, account for stretching. These will later be used in combination with global channel values    
    mincz = min(minoz) / stretchfac
    maxcz = max(maxoz) / stretchfac
    
    # Actually the above is probably NOT necessary. Stretching doesn't matter. We only care about the faction within the
    # object coordinates - whether they are stretched or not makes no difference at all
    c_min = min(minoz)
    c_max = max(maxoz)         


# Delete all existing renzogram components
for ob in bpy.data.objects:
    # Name must contain the region prefix and Renzogram
    if regionname.split('_RegionWire')[0] in ob.name and '_Renzogram' in ob.name:
        ob.name = '*****'
        # Remove the object from all the scenes it's linked to
        for objectscene in ob.users_scene:
            objectscene.objects.unlink(ob)


# Warn user they might not see anything if the thickness is zero
if AP.cthk == 0.0:
    print('Contours of zero thickness will be displayed as wireframes, which may not show up clearly in the 3D view in textured mode.')


# MAIN CONTOUR PLOTTING CODE
for i in range(subcube.shape[0]):
    # Show "i+1" to make it more obvious when it's completed
    sys.stdout.write('\r')
    sys.stdout.write('Generating channel '+str(i+1)+' of '+str(subcube.shape[0]))
    sys.stdout.flush()
    slice = subcube[i,:,:]
    
    # If actual values, just use the given minimum as the contour level to plot
    if AP.mappingmode == 'actual':
        clevel = AP.cmin
        
    # If normalised values, scale to the requested fraction of the data
    if AP.mappingmode == 'norm':
        maxslice = numpy.nanmax(slice)
        clevel = AP.cmin * maxslice
        print('Current normalised contour level :',round(clevel,5),'in actual units')
        # Only need to do this when using normalised levels; for actual values users obviously know the level because they've
        # set it themselves !

    # Empty lists for vertices and faces
    vertlist = []
    facelist = []
    # Index of vertex throughout the entire mesh. Needed since we'll be generating a separate vertex sequence for each
    # contour
    nv = 0   

    # Create the contour as a list of x,y coordinates. For renzograms we only plot a single level.         
    contours = measure.find_contours(slice, clevel) 
        
    for p in range(len(contours)):
        currentcontour = contours[p]
        
        for q in range(len(currentcontour)):
            x, y = currentcontour[q]
            # The find_contours algorithm is not perfect and generates quite a lot of nans, which Blender can handle but
            # crashes when trying to process them in any way            
            if str(x) != 'nan' and str(y) != 'nan':
                # Have to have a z position so use 0.0 arbitrarily                
                vertlist.append([float(x),float(y),0.0])
                facelist.append([nv,nv+1])
                
                nv = nv + 1
                
        # Since each line is a single vertex, but facelist consists of pairs, remove the final entry as it will refer to
        # vertices that do not exist
        if len(facelist) > 1:
            del facelist[-1]


    # Only proceed if some points were found...
    errorcheck = False
    if nv == 0:
        print('No points found ! Try using a different contour level.')
        errorcheck = True
    
    # ... and if the number of vertices won't be insane
    if nv >= DP.contnvert:
        print('Warning - contours would risk memory problems ! Try using a larger step or a smaller interval.')
        print('Alternatively, see the Developer tab -> Contour control panel to increase the vertex limit.')
        errorcheck = True
    
    if (nv < DP.contnvert) and (nv > 0):
        errorcheck = False
          
    
    if errorcheck == False:
        contourname = regionname.split('_Region')[0]+'_Renzogram'+str(i)
                    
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
        ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(bpy.data.objects[regionname])
        
        # Now we can use these to set the region position. As when extracting the cubelet, values are rounded UP so as to be
        # inside the region
        contob.location[0] = math.ceil(ox - (osx/2.0))
        contob.location[1] = (oy - osy/2.0) + (i*stretchfac)
        contob.location[2] = math.ceil(oz - (osz/2.0))
        
        # If the contour thickness is non-zero, use the skin modifer
        if AP.cthk > 0.0:
            # Make object selected an active so we can add the skin modifier
            contob.select = True
            bpy.context.scene.objects.active = contob
            bpy.ops.object.modifier_add(type='SKIN')
            
            # Skin modifer requres a "root" vertex. We can set this in edit mode. I don't think it matters which vertex we
            # use so just take the first one
            # Possibility that mesh will be empty, so obviously we can't set a root vertex in that case
            if len(me.vertices) > 0:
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
            contmat = bpy.data.materials[contourname]
            contmat.type = 'WIRE'
        
        # Now the material definitely exists, we can give it the user's requested colour
        if bpy.data.materials.get(contourname) is not None:
            contmat = bpy.data.materials[contourname]

            # To set the colour where we are, as a fraction in the selected colour space
            if AP.map_colourspace == 'local':
                fraction = float(i) / float(subcube.shape[0])
            if AP.map_colourspace == 'global':
                # Convert local index to global channel
                fraction = ( float(i) + ((oy - osy/2.0)/stretchfac) ) / float(sizez)
            if AP.map_colourspace == 'selected':
                # Convert local index to global channel, then to position in selected range
                fraction = (( float(i) + ((oy - osy/2.0)/stretchfac) ) - mincz ) / (maxcz-mincz)
            
            # Get RGB values from the colour map using the supplied function
            contmat.diffuse_color = getcolour(fraction)
             
        # Assign the material to the contour object   
        contob.data.materials.append(contmat)
        
        # Deselect everything (since we need to move it to a new layer, we need to deselect it first or it won't be
        # deselected)
        bpy.ops.object.select_all(action='DESELECT')
        
        # Set layers - see the import region button code !
        contlayers = [False]*20
        contlayers[7] = True
        contob.layers = contlayers
     

# 2) CREATE THE COLOUR BAR
# First, remove any existing textures, materials and objects of the specified name
oldob  = bpy.data.objects.get(region.name.split('_RegionWire')[0]+'_RenzogramColourBar')
oldmat = bpy.data.materials.get(region.name.split('_RegionWire')[0]+'_RenzogramColourBar')
oldtex = bpy.data.textures.get(regionname)

if oldtex is not None:
    oldtex.name = '****'
if oldmat is not None:
    oldmat.name = '****'
if oldob is not None:
    oldob.name = '****'
    # Try to unlink this object from all scenes
    for thisscene in bpy.data.scenes:
        try:
            thisscene.objects.unlink(oldob) 
        except:
            pass  
        
    # We may as well remove the axis ticks and labels too
    for ob in bpy.data.objects:
        # We should have put the "Renzo" string in the object name, but never mind... now we just have to ensure we don't
        # delete the axes ticks and labels !
        if region.name.split('_RegionWire')[0] in ob.name and 'Axes' not in ob.name:
            # Again, remove from all scenes
            for thisscene in bpy.data.scenes:
                if 'RenzogramColourBarLabel' in ob.name:
                    try:
                        ob.name = '*****'
                        thisscene.objects.unlink(ob)
                    except:
                        pass 
                if 'RenzogramVelocityLabel' in ob.name:
                    try:
                        ob.name = '*****'
                        thisscene.objects.unlink(ob) 
                    except:
                        pass                         
                if 'RenzogramVelMajorTicks' in ob.name:
                    try:
                        ob.name = '*****'
                        thisscene.objects.unlink(ob) 
                    except:
                        pass 
                if 'RenzogramVelMinorTicks' in ob.name:
                    try:
                        ob.name = '*****'
                        thisscene.objects.unlink(ob)
                    except:
                        pass 

    
# Now create the actual colour bar object as a plane
bpy.ops.mesh.primitive_plane_add()
                
# The newly-created object will be selected (and active) by default
colourbar = bpy.context.selected_objects[0]

colourbar.name = region.name.split('_RegionWire')[0]+'_RenzogramColourBar'

# Set the position
colourbar.location[0] = region.location[0] + 1.1*(region.dimensions[0]/2.0)
colourbar.location[1] = region.location[1] + region.dimensions[1]/2.0
colourbar.location[2] = region.location[2]

# Set rotation (other axes are 0 by default)
colourbar.rotation_euler[0] = numpy.radians(90.0)

# Set scale
colourbar.scale[0] = region.scale[0]*0.025
colourbar.scale[1] = region.scale[2]*0.5


# Next, generate the colour bar image to use as a texture. Create a blank map of fixed size :
colourmap = numpy.zeros((100,10))
# To generate the colours we need the fraction to convert to an RGB value. First we need the channel range we'll use for the
# colour map :
# AP.map_colourspace == 'local', not needed, can just go 0..100.
# AP.map_colourspace == 'global', get min and max values for Outline object
# AP.map_colourspace == 'selected', get min and max values for all selected regions
# We will also need the velocity values for the min/max channels so we can set the ticks in the axes, but that we can handle
# later.

# Global colour space : get the minimum and maximum "channel" numbers of the whole cube (not really channels since we don't
# need to account for stretching)
if AP.map_colourspace == 'global':
    dmode = CP.viewmode
    cubename = dmode+'WholeCubeAxes_Outline'
    outline = bpy.data.objects[cubename]
    
    # Note that Region and Outline scale/dimensions ratios are different - have to correct by x2 for regions, not needed for
    # Outline
    c_min = outline.location[1] - outline.scale[1]
    c_max = outline.location[1] + outline.scale[1]

    # Script operates on one object at a time - we need to generate a colour map for each one, which requires the channel
    # range of each object for 'global' colour space. Already set these values for 'selected' colour space, and they aren't
    # needed at all for 'local'. 
    cr_min = region.location[1] - region.scale[1]/2.0
    cr_max = region.location[1] + region.scale[1]/2.0
    
# Set the region channel range for the local case, just to make generating the colour maps syntactically identical in all
# cases
if AP.map_colourspace == 'local':
    cr_min = 0.0
    cr_max = 100.0
    c_min = 0.0
    c_max = 100.0
    
# Now we can compute the image array itself    
c = cr_min
for i in range(100):
    cfrac = (c - c_min) / (c_max - c_min)
    colourmap[i,:] = cfrac
    c = c + ((cr_max - cr_min)/100.0)

# Convert the array to an image, using a routine imported from MakeMap_File
fullcolourmap = makecolourimage(colourmap)

# Save it to a file
fullcolourmap.save(blenddir+'/VelocityMaps/'+regionname+'_renzobar.png')


# Finally, we apply the colour bar image as a shadeless texture material
mat = bpy.data.materials.new(name=colourbar.name)

# Whether using a new or existing material, set all parameters - doesn't take any time and ensures all settings will be
# correct    
mat.use_shadeless = True
mat.diffuse_color = [1.0,1.0,1.0]

tex = bpy.data.textures.new(regionname, 'IMAGE')
tex.use_mipmap = False
tex.use_interpolation = False
tex.filter_type = 'BOX'
tex.filter_size = 0.1

mat.texture_slots.add()
mattex = mat.texture_slots[0]
mattex.texture = tex
mattex.blend_type = 'MULTIPLY'
mattex.texture_coords = 'ORCO'
# Don't need to put this image upside-down, unlike most cases
#mattex.scale[1] = -1 
                
# Now we can load the image to the texture    
imfilename = blenddir+'/VelocityMaps/'+regionname+'_renzobar.png'
img = bpy.data.images.load(imfilename)
tex.image = img

# Finally, assign the material to the object
colourbar.data.materials.append(mat)


# 3) CREATE THE VELOCITY AXIS
# Unlike when creating the 3D axis, the velocity colour scale is linear. So all we need is to find the extreme values for the
# limits and set the interval at which to create major/minor ticks.
# Duplicates a lot of code from RealAxes - easier than trying to modify the existing script. This is still an extensive 
# procedure though:
# PSEUDOCODE :
# - Calculate the velocity range spanned and the minor/major tick steps
# - Create lists of the WCS values for the minor and major ticks 
# - Create corresponding lists of the pixel coordinates for plotting the minor and major ticks

# A) SUBROUTINES
# Find the minimum and maximum velocity (or other WCS) values, used to determine the tick interval later on
def limits():
    global region, cr_min, cr_max, AP
    # Place cursor at centre of region
    # Now we get the 3D cursor postion    
    for thing in bpy.context.window.screen.areas:
        if thing.type == 'VIEW_3D':
            space = thing 
    
    space.spaces[0].cursor_location[0] = region.location[0]
    space.spaces[0].cursor_location[2] = region.location[2]
    
    # Place cursor at lowest channel, get velocity
    space.spaces[0].cursor_location[1] = region.location[1] - region.dimensions[1]/2.0
    exec(bpy.data.texts['WhereAmI.py'].as_string())
    vel_max = float(AP.wcvel)
    
    # Place cursor at highest channel, get velocity
    space.spaces[0].cursor_location[1] = region.location[1] + region.dimensions[1]/2.0
    exec(bpy.data.texts['WhereAmI.py'].as_string())
    vel_min = float(AP.wcvel)    

    return vel_min, vel_max


# Set the minor and major tick intervals in WCS units. Use increments of 1, 5, 10, and 30 units.
# Try to have at least 2-3 major ticks but not more than 10, except in extremes.
# This probably needs to be more robust to large / small values, not sure what to do if the user wants to use something
# stupid like frequency...
def setticks(coordrange):   
    # Extremes : script will not proceed any further, and revert to using pixel coordinates
    if coordrange >=100000.0:
        return False, False

    if coordrange < 11.0:
        return False, False  
      
    # More typical values
    if coordrange >=50000.0 and coordrange <100000.0:
        majstep = 10000.0
        minstep = 1000.0     
    
    if coordrange >=10000.0 and coordrange <50000.0:
        majstep = 5000.0
        minstep = 500.0 

    if coordrange >=5000.0 and coordrange <10000.0:
        majstep = 1000.0
        minstep = 100.0 
    
    if coordrange >=1500.0 and coordrange <5000.0:
        majstep = 500.0
        minstep = 50.0 
    
    if coordrange >=500.0 and coordrange <1500.0:
        majstep = 200.0
        minstep = 25.0   
    
    if coordrange >=300.0 and coordrange <500.0:
        majstep = 100.0
        minstep = 10.0
    
    if coordrange >=100.0 and coordrange <300.0:
        majstep = 50.0
        minstep = 5.0
       
    if coordrange >= 50.0 and coordrange < 100:
        majstep = 10.0
        minstep = 5.0      
    if coordrange >= 11.0 and coordrange <=50:  # 11 just to ensure at least 2 major
        majstep = 5.0
        minstep = 1.0
           
    return majstep, minstep


# Create lists of the minor and major tick velocity values. We'll use these to both write the labels and figure out pixel
# positions
def wcsticklist(minpos, maxpos, posminstep, posmajstep):
    minticklist = []
    majticklist = []
    
    currentpos = minpos
    
    # Starting at the minimum tick position, increase by the step size and test each position to see if it's a minor or major
    # tick. Thus we create two lists of unique values.
    while currentpos <= maxpos:
        # Set tick type to be minor by default since that's what we rounded to to
        # get the first value (and the check will remove it from the major list if
        # necessary anyway)
        ticktype = 'Minor'
        
        # Round current position to position of nearest major value (remember this will also be at the same place as a minor
        # tick, and the initial position corresponds to a minor tick position)
        roundedpos = posmajstep * round(float(currentpos)/posmajstep)
        
        # If the actual and rounded positions agree (to within a high tolerance), then we know the current position is that
        # of a major tick. Otherwise do nothing, since default tick type is minor.
        if abs(currentpos-roundedpos) <= (posminstep*0.001):
            ticktype = 'Major'
        
        # Now we round the current position back to that of the nearest minor tick, so we'll sample every possible minor tick
        croundedpos = posminstep * round(float(currentpos)/posminstep)  
        
        # Add the tick position to the appropriate list
        if ticktype == 'Major':
            majticklist.append(croundedpos)
        
        if ticktype == 'Minor':
            minticklist.append(croundedpos)
     
        # Go to the next tick. Use the rounded current position for extra safety
        currentpos = croundedpos + posminstep               
    return minticklist, majticklist


# Create lists of the tick pixel positions. These will be used for drawing the ticks themselves. Unlike in the RealAxes
# script, the tick intervals in colour space will always be linear. This means they can be calculated as a fraction of the
# range spanned rather than using world coordinates.
# Requires as input the pixel range of the colour bar, the corresponding velocity range, and a list of velocity values to
# plot
def pixticklist(yp_min,yp_max,v_min,v_max,poslist):
    pixllist = []
    
    m = (yp_max - yp_min)/(v_max - v_min)
    c = yp_max - (m*v_max)
    
    for vel in poslist:
        yp = m*vel + c
        pixllist.append(yp)
        
    return pixllist
        

# Draw the ticks as short lines. Again truncated to only handle velocities. User supplies the y-axis positions. Also creates
# the verticle line, if need be (called twice, but only need to draw the line once)
def drawticks(ticpixpos, name, ticksize, doline):
    global dmode, lstretchfac, regionname, mat, scn, colourbar, sizex, sizey, sizez
    
    xpos = colourbar.location[0] + (colourbar.scale[0])*1.25
    yoffset = 0.0 #colourbar.location[2] - (sizey/2.0)
    zpos = colourbar.location[1]
     
    # Create a new mesh
    me = bpy.data.meshes.new(regionname.split('_RegionWire')[0]+name)

    # Create a list of vertices and faces
    for pixpos in ticpixpos:       
        verts = []
        faces = []
        
        for i in range(len(ticpixpos)):
            tpos = ticpixpos[i]
            
            verts.append((xpos, zpos, ticpixpos[i])) 
            verts.append((xpos+ticksize, zpos, ticpixpos[i]))
     
    # Now create the faces themselves. The extension vertex is always one high than its axial counterpart.
    i = 0   # Vertex index
    while i < len(verts):
        faces.append([i,i+1])
        i = i + 2
        
    # If we also need the vertical line, add this now
    if doline == True:
        verts.append((xpos, zpos, colourbar.location[2] - (colourbar.scale[1])))
        verts.append((xpos, zpos, colourbar.location[2] + (colourbar.scale[1])))
        faces.append([i,i+1])
                    
    # Create the mesh. Syntax is verts list, edge list, face list        
    me.from_pydata(verts, faces, faces)
  
    # Create the object
    ob = bpy.data.objects.new(regionname.split('_RegionWire')[0]+name, me)
    
    # Create or retreive the wireframe material
    if bpy.data.materials.get('AxesWire') is not None:
        axmat = bpy.data.materials['AxesWire']
    else:
        axmat = bpy.data.materials.new(name='AxesWire')
        axmat.use_shadeless = True
        axmat.type = 'WIRE'
        axmat.diffuse_color = bpy.data.scenes['Blender Data'].figures_props.axes_colour    
    
    ob.data.materials.append(axmat)
    
    # Make sure the object is displayed in realtime as a wireframe
    ob.show_wire = True
        
    # Link the object to the scene
    scn.objects.link(ob)
    
    # Make unselectable
    ob.hide_select = True                


# Add the tick velocity labels. Unlike the RealAxes version, this can be identical in both 3D and 2D modes since this is
# for the vertical colour bar
# Requires : list of pixel positions, list of corresponding wcs values, major tick size, name of input region, whether or not
# to add the main label for the axis itself
def addlabels(ticpixpos,tickwcs,coord,mjtksz,thisregname,showmain):
    global sexconv, math, mathutils, mode, sizex, sizey, sizez 
    
    xpos = colourbar.location[0] + (colourbar.scale[0])*1.25
    yoffset = 0.0 #colourbar.location[2] - (sizey/2.0)
    zpos = colourbar.location[1]
   
    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')  
      
    # Create or retrieve the text material
    # Check if the axes material exists and if not, create it
    if bpy.data.materials.get('AxesSolid') is not None:
        mat = bpy.data.materials['AxesSolid']
    else:
        mat = bpy.data.materials.new(name='AxesSolid')
        mat.use_shadeless = True
        mat.diffuse_color = bpy.data.scenes['Blender Data'].figures_props.axes_colour
       
    # Create the labels       
    for i in range(len(ticpixpos)):     
        wcs = tickwcs[i]

        # Can set x,z position ahead of time, but for y position we need the objec dimensions
        xpix = xpos + (1.2*mjtksz)
        zpix = zpos
        labnameprefix = str(thisregname)+'_RenzogramVelocityLabel_'         
 
        # Create the label as a font object
        NewFontOb = bpy.data.curves.new(type="FONT",name=labnameprefix+str(i).zfill(3))
        NewLabelOb = bpy.data.objects.new(labnameprefix+str(i).zfill(3),NewFontOb)
        if coord == 'Velocity':
            NewLabelOb.data.body = str(float(wcs)) 
               
        # Object must be selected and linked to scene to reset the origin
        NewLabelOb.select = True
        scn.objects.link(NewLabelOb)
        
        # Linking to scene does not necessarily update it automatically
        bpy.context.scene.update()
        
        # Rotate to face the XY projection
        NewLabelOb.rotation_euler[0] = math.radians(90.0)
        
        # Now that the object exists we can work out its y position and set its location
        ypix = ticpixpos[i] - (NewLabelOb.dimensions[1]/2.0)
        NewLabelOb.location = (xpix,zpix,ypix)        
        
        # Apply the materials
        NewLabelOb.data.materials.append(mat)
        
        # Set the origin to the cursor position
        bpy.context.scene.cursor_location = Vector((xpix, zpix, ticpixpos[i]))
        bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

                  
        # Set scale based on the major tick size. An alternative might be to use the interval between the minor ticks (would
        # have to supply this to the function)   
        velscale = mjtksz   
        # Apply the scaling
        NewLabelOb.scale = ((velscale, velscale, velscale))
        AP.fscale = velscale 
        # Note that we have to manually set the object scale here. The update function from the GUI is implicitly disabled
        # since the region is unselected, so all setting the GUI value does here is alter the GUI itself.
        
        bpy.context.scene.update() 
        
        # Alternatively, a better method is to use the existing axes labels for consistency, if they exist
        # If either exist, use the RA for the scale unless it doesn't exist, in which case use Dec
        if bpy.data.objects.get(CP.viewmode+regionname+'Axes_RALabel_000') is not None or bpy.data.objects.get(CP.viewmode+regionname+'Axes_DecLabel_000') is not None:
            if bpy.data.objects.get(CP.viewmode+regionname+'Axes_RALabel_000') is not None:
                scalerefob = bpy.data.objects.get(CP.viewmode+regionname+'Axes_RALabel_000')
            if bpy.data.objects.get(CP.viewmode+regionname+'Axes_RALabel_000') is None:
                scalerefob = bpy.data.objects.get(CP.viewmode+regionname+'Axes_DecLabel_000')
            
            velscale = scalerefob.scale[0]
            
            NewLabelOb.scale = ((velscale, velscale, velscale))
            AP.fscale = velscale 
            bpy.context.scene.update()    
        
        # Apparently we need to do this for the scaling to alter the object dimensions when we retrieve it in the script
        bpy.context.scene.update()
        
        NewLabelOb.select = False
                               
                               
    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')
    
    
    # Optionally create the axis label
    if showmain == True:
        xpix = xpos + (1.35*mjtksz)
        ypix = colourbar.location[2] - colourbar.scale[1]
        zpix = zpos
        labnameprefix = str(thisregname)+'_RenzogramColourBarLabel'         
 
        # Create the label as a font object
        NewFontOb = bpy.data.curves.new(type="FONT",name=labnameprefix+str(i).zfill(3))
        NewLabelOb = bpy.data.objects.new(labnameprefix,NewFontOb)  # No need for a numerical suffix, only 1 per region
        
        # Object must be selected and linked to scene to rest the origin and set its position
        NewLabelOb.select = True
        scn.objects.link(NewLabelOb)
        
        NewLabelOb.location = (xpix,zpix,ypix)
        
        # Set the text to display
        velcon = AP.spectral_menu
        if velcon == 'default':
            veltext = 'Velocity [km/s]'
        if velcon == 'felo':
            veltext = 'Velocity [km/s]'
        if velcon == 'velo':
            veltext = 'Velocity [km/s]'
        if velcon == 'relat':
            veltext = 'Velocity [km/s]'
        if velcon == 'pix':
            veltext = 'Channel'
        if velcon == 'freq':
            veltext = 'Frequency [MHz]'
        NewLabelOb.data.body = veltext   
        
        # Rotate to vertical, facing the XY projection
        NewLabelOb.rotation_euler[0] = math.radians(90.0)
        NewLabelOb.rotation_euler[1] = math.radians(-90.0)
        NewLabelOb.rotation_euler[2] = math.radians(0.0)
        
        bpy.context.scene.update()
                 
        # Make it white
        NewLabelOb.data.materials.append(mat)

                  
        # Set scale based on the major tick size. An alternative might be to use the interval between the minor ticks (would
        # have to supply this to the function)    
        velscale = mjtksz*2.0   
        # Apply the scaling - as before, set both the object itself and the GUI
        NewLabelOb.scale = ((velscale, velscale, velscale))
        AP.fscale = velscale
        bpy.context.scene.update()  
        
        # Alternatively, a better method is to use the existing axes labels for consistency, if they exist
        # If either exist, use the RA for the scale unless it doesn't exist, in which case use Dec
        if bpy.data.objects.get(CP.viewmode+regionname+'Axes_RALabel_000') is not None or bpy.data.objects.get(CP.viewmode+regionname+'Axes_DecLabel_000') is not None:
            if bpy.data.objects.get(CP.viewmode+regionname+'Axes_RALabel_000') is not None:
                scalerefob = bpy.data.objects.get(CP.viewmode+regionname+'Axes_RALabel_000')
            if bpy.data.objects.get(CP.viewmode+regionname+'Axes_RALabel_000') is None:
                scalerefob = bpy.data.objects.get(CP.viewmode+regionname+'Axes_DecLabel_000')
            
            velscale = scalerefob.scale[0]
                        
            # Implicitly calls an update function to set the font scales
            AP.fscale = velscale
            bpy.context.scene.update()  
               
        
        # Set the x-position so as not to overlap with the ticks. There *should* always be at least one major tick, but there
        # might not be !
        vellab = None
        # Update the position, accounting for velocity labels so we avoid overlap
        for ob in bpy.data.objects:
            if thisregname+'_RenzogramVelocityLabel_000' in ob.name:
                vellab = ob
                        
        # If a major tick was found, use that to set the position of the label
        if vellab is not None:
            newxpos = vellab.location[0] + (1.25*vellab.dimensions[0]) + (1.25*mjtksz)
        # Just in case there is no major tick label at all, use the tick size instead
        if vellab is None:
            newxpos = 1.25*mjtksz
        NewLabelOb.location[0] = newxpos
               
        # Apparently we need to do this for the scaling to alter the object dimensions when we retrieve it later in the
        # script, else the size is read as zero even though it isn't !
        bpy.context.scene.update() 
        
        # And now set the vertical position, so as to centre the text 
        newypos = colourbar.location[2] - (0.5*NewLabelOb.dimensions[0])
        NewLabelOb.location[2] = newypos

        # Just in case we need it again
        bpy.context.scene.update()
       
        # Finally, set its origin. We can do this based entirely on the object's current position and size, since the origin
        # is now at the lower right
        newxpos = NewLabelOb.location[0] - NewLabelOb.dimensions[1]
        newypos = NewLabelOb.location[1]
        newzpos = NewLabelOb.location[2] + (NewLabelOb.dimensions[0]/2.0)
        bpy.context.scene.cursor_location = Vector((newxpos, newypos, newzpos))
        bpy.ops.object.origin_set(type='ORIGIN_CURSOR')      

          
    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')
    
    # Make all unselectable
    for ob in bpy.data.objects:
        if (thisregname in ob.name) and (coord in ob.name) and ('Label' in ob.name) or (ob.name == NewLabelOb.name):
            ob.hide_select = True 
        
        # Keep the axis label selectable so the user can manually reposition it
        if 'RenzogramColourBarLabel' in ob.name:
            ob.hide_select = False


# Set the origin positions of the labels
def setorigins():   
    # Get the current cursor position so we can reset it later   
    oldcpos = bpy.context.scene.cursor_location
    
    # # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')

    prefix = regionname+'_RenzogramVelocityLabel'       
    for ob in bpy.data.objects:
        if prefix in ob.name:
            ob.hide_select = False
            ob.select = True
            # Origin should be at left centre of object
            obxc = ob.location[0]
            obyc = ob.location[2] + (ob.dimensions[1]/2.0)  # Mixing axes due to rotation   
            obzc = ob.location[1]       
        
            # Reposition the 3D cursor
            bpy.context.scene.cursor_location = Vector((obxc, obzc, obyc))
        
            # Set the object origin to the cursor position
            bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
            
            # In the addlabels routine the labels scale has been altered after setting its initial position. Now that
            # everything has been finalised, we need to shift the vertical position slightly so it will be centred on the
            # adjacent tick
            ob.location[2] = ob.location[2] - (ob.dimensions[1]/2.0)             
            
            ob.select = False
            ob.hide_select = True
        
    # Restore the 3D cursor position        
    bpy.context.scene.cursor_location = oldcpos
    
                

# B) MAIN TICK CREATION CODE
# Get the limits of the world coordinates. Velocity is corrected for unit scaling.
minv, maxv = limits()
velrange = maxv-minv

if ('nan' in str(velrange)):
    print('Aaargh, there\'s a horrible problem with the velocity axis.')
    print('Aborting script and reverting to pixel values for safety. Please consider')
    print('reporting this error so it can be fixed properly.')
    CP.good_wcs = False

# Limited velocity range because the code is designed for sexigesimal format. This needs to be made more robust, especially
# if the user wants to use frequency which may require sub-integer intervals
# Get the velocity convention to use (frequency, radio, optical)    
vtype = bpy.data.scenes['Blender Data'].analysis_props.spectral_menu
if vtype == 'freq':
    velcon = 'optical'  # Has to be set syntactically, but not actually used
if vtype == 'velo':
    velcon = 'radio'
if vtype == 'felo':
    velcon = 'optical'
if vtype == 'relat':
    velcon = 'relativistic' 
    
if velcon == 'radio' or velcon =='optical' or velcon == 'freq': #or velcon == 'MHz' or velcon == 'GHz':
    if velrange < 11.0:
        print('Velocity range is too small. Reverting to pixels.')
        print('Higher resolution support will be implemented in a future version of FRELLED.')
        print('If using GHz, you can try MHz instead.')
        CP.good_wcs = False

# Calculate the minimum and minor tick intervals for each axis. Also sets the WCS check to be false if the range is too
# extreme
velmajstep, velminstep = setticks(velrange)  

# By now we've done a myriad on checks as to whether we can use the WCS or not. Only proceed to actually create the WCS axes
# if everything's okay
if bpy.data.scenes['Blender Data'].custom_props.good_wcs == True:

    # Set the position of the first tick, by rounding the actual minmum value to the nearest minor tick interval.
    minvel = velminstep * math.ceil(float(minv)/velminstep)

    # Create lists of the WCS values for the minor and major ticks 
    velminticks, velmajticks = wcsticklist(minvel, maxv, velminstep, velmajstep)

    # Create lists of the pixel positions of the minor and major ticks (note this is different from the equivalent function
    # in RealAxes as here we are working in colour space_
    # Syntax : pixticklist(yp_min,yp_max,v_min,v_max,poslist) 
    # Weird mix of dimensions because of rotation       
    yp_min = colourbar.location[2] - colourbar.scale[1]
    yp_max = colourbar.location[2] + colourbar.scale[1]
    
    velmintickspix = pixticklist(yp_min, yp_max, minv, maxv, velminticks)
    velmajtickspix = pixticklist(yp_min, yp_max, minv, maxv, velmajticks)
    
    
    # Major tick size. Set this as a fixed fraction of the largest axes size.
    # No need to worry about cube stretching for this - the axes size is for display purposes only, so depends only on the
    # size of the region in Blender units
    regsizes = [region.dimensions[0], region.dimensions[1], region.dimensions[2]]
    #mjtksz = max(sizex,sizey,sizez*(sizex/sizez))
    mjtksz = max(regsizes)
    mjtksz = mjtksz*0.025    # 2.5% of maximum axis length seems to give nice results

    # Minor tick size
    mntksiz = mjtksz*0.5
    
    # Draw minor and major ticks, and the vertical line
    drawticks(velmintickspix, '_RenzogramVelMinorTicks', mntksiz, doline=True)
    drawticks(velmajtickspix, '_RenzogramVelMajorTicks', mjtksz, doline=False)

    # Add the text labels. Syntax : list of pixel positions, list of corresponding 
    # wcs values, coordinate type, major tick size, name of input region, whether to add the axis label
    addlabels(velmajtickspix,velmajticks,'Velocity',mjtksz,regionname.split('_RegionWire')[0],showmain=True)
    
    # Set the origin position of the text labels so that they will rescale nicely
    setorigins()

       

# 4) TIDYING UP THE SCENES
# For all objects on the current (FITS Data) scene, unlink them from here and link them to the desired final scene. Create a
# list as we go so we can set the layers when back in the main scene
contoblist = []
for ob in bpy.context.scene.objects:
    scn.objects.unlink(ob)
    final_scene.objects.link(ob)
    contoblist.append(ob)
    
# Change back to the original scene
bpy.context.screen.scene = final_scene

# Now can set the layers. I don't know why this needs to be set, since the objects have already had their layers specified, 
# but it is
for ob in contoblist:
    oblayers =[False]*20
    oblayers[7] = True
    ob.layers = oblayers
    
# Make the colour bar unselectable
colourbar.hide_select = True

# Enable modal views
CP.use_modal_views = True

print('Done !')