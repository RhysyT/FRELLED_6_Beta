# Generate axes using pixel values. Useful if no WCS present, or if the data is too small to show meaningful ticks. Much 
# simpler than the WCS version - no need to convert to sexigesimal or check exact positions.

# The one complication is the unlikely possibility that we'd want pixel axes for stretched cubes. In this case the Blender 
# positions are no longer equal to the pixel values.

# For consistency, throughout the code the X,Y,Z axes are often referred to as right ascension, declination, and velocity or 
# channel.

# Script executed by : GenerateRegionMapButton.py; LoadDataButton.py;  RecalculateAxesButton.py

import bpy
import astropy
from astropy.io import fits as pyfits
from astropy.wcs import WCS
import os
import datetime
import os
import math
from math import modf
import mathutils

# Change to the 2D or 3D scene
bpy.context.screen.scene = bpy.data.scenes[bpy.data.scenes['Blender Data'].custom_props.viewmode]

# Get current scene
scn = bpy.context.scene

# Get the current cursor position so we can reset it later. We need to convert it to a list otherwise this is just a label for 
# the property, not an independent variable. I don't know why we don't need to do this with RealAxes, but there we go. 
oldcpos = list(bpy.context.scene.cursor_location)

# Change to the directory where the .blend file is
blenddir = bpy.path.abspath("//")
os.chdir(blenddir)

# Disable the font scale update function. This means we can set the GUI parameter within this script (once a good scale has 
# been determined) without causing the update function to recursively call this script.
AP = bpy.data.scenes['Blender Data'].analysis_props
CP = bpy.data.scenes['Blender Data'].custom_props
CP.doupdatescales = False

# Similarly for the whole cube
AP.dorescale = False

# Change to layer 5
scnlayers = [False]*20
scnlayers[4] = True
scn.layers = scnlayers

# Deselect everything     
bpy.ops.object.select_all(action='DESELECT')

fitsname = CP.fullfilename

# Get the size of the data
fitsfile = pyfits.open(fitsname)
image  = fitsfile[0].data
header = fitsfile[0].header

sizez = image.shape[0]	# No. channels					
sizey = image.shape[1]	# No. y pixels
sizex = image.shape[2]	# No. x pixels

# Are we generating axes for the whole cube or a specific object ?
mode = CP.axistype
# 'Cube' = whole data, 'Object' = object set in an external script
# External script should have checks to ensure object scaling is always positive, and possibly constrain position and scaling 
# values to be integers

# Specify which FITS file to use, based on which script called this one
if mode == 'Cube':
    fitsname = CP.fullfilename
if mode == 'Object':
    fitsname = AP.analysis_fullfilename


# We'll also decide if we want to generate 3D (simple) or 2D (more complicated) axes
dmode = CP.viewmode


# Optionally scale the data so that the Z-axis is equal to the X axis
# If we're plotting the axes for the whole cube, we'll need to apply this to most WCS operations. But if we're using an object,
# we'll only need it when calculating velocity values.
gstretchfac = 1.0   # Global
lstretchfac = 1.0   # Local
cubestretch = CP.do_stretch
if cubestretch == True:
    if mode == 'Cube':
        gstretchfac = sizex/sizez
        lstretchfac = sizex/sizez
    if mode == 'Object':
        gstretchfac = sizex/sizez
        lstretchfac = 1.0
# Could probably replace this with a call to getstretch, but... meh.        
     

# If we're using the whole cube, the origin will be at 0.
xoffset = 0.0
yoffset = 0.0
zoffset = 0.0

# If we're using an object, the origin will be offset. The mininum and maxmimum positions are used when determining the limits 
# and where to place the ticks.
if mode == 'Object':
    ob = bpy.data.objects[AP.regobaxes]
    obname = ob.name
    sizex = ob.dimensions[0]
    sizey = ob.dimensions[2]
    sizez = ob.dimensions[1]    # Channels
    
    xoffset = ob.location[0] - (sizex/2.0)
    yoffset = ob.location[2] - (sizey/2.0)
    zoffset = ob.location[1] - (sizez/2.0)
    
# If we're using an object, we'll want to create an outline of the same pixel dimensions as the object itself. We'll only want 
# to use the stretch factor to correct for the velocity/pixel calculation, so it's not needed here.

 
# Default region name, used as a prefix for all created axes objects
# Using dmode as a prefix ensures we can have different objects in different scenes
regname = dmode+'WholeCubeAxes_'
if mode == 'Object':
    regname = dmode+obname+'Axes_'
    print('Generating axes for',ob.name,'...')
 
# Delete any existing objects
obs = bpy.data.objects
for ob in obs:
    if regname in ob.name:
        obs.remove(ob,do_unlink=True) 
        
        

# CREATE MAIN OUTLINE
# For now we'll just create a wire mesh as this is the simplest thing to do.
# An alternative would be to use a wireframe modifier (note : this requires the mesh to have scaling applied).
    
# Create a cube. This operation automatically deselects everything else.
bpy.ops.mesh.primitive_cube_add()

ob = bpy.context.selected_objects[0]
ob.name = regname+'Outline'

# Ensure layer 5 is active. This is where we'll place the axes stuff. This layer needs to be active otherwise editing
# operations will not work.
scnlayers = scn.layers
scnlayers[4] = True         # Display the axes layer
scn.layers = scnlayers

# Get mesh data
me = ob.data

# Get faces to delete (unfortunately the [:] syntax does not work for the selection operation so we have to iterate)
for i in range(0, len(me.polygons[:])):
    me.polygons[i].select = True

# Go into edit mode
bpy.ops.object.mode_set(mode = 'EDIT')

# Delete all the selected faces
bpy.ops.mesh.delete(type='ONLY_FACE')

# Back to object mode
bpy.ops.object.mode_set(mode = 'OBJECT')

# Put the object on only the axes layer
oblayers = [False]*20
oblayers[4] = True
ob.layers = oblayers


# Check if the axes material exists and if not, create it
if bpy.data.materials.get('AxesWire') is not None:
    mat = bpy.data.materials['AxesWire']
else:
    mat = bpy.data.materials.new(name='AxesWire')
    mat.use_shadeless = True
    mat.diffuse_color = bpy.data.scenes['Blender Data'].figures_props.axes_colour
    mat.type = 'WIRE'
    
# Also set the Blender 3D display colour for wireframes. Although this is set in the Figures script, the "load images" button
# also runs the display script, which sets this to a default. But by the time this script is run, the axes_colour parameter
# will have been set
bpy.context.user_preferences.themes['Default'].view_3d.wire = bpy.data.scenes['Blender Data'].figures_props.axes_colour
    
# Assign the wire material to the main axis grid
ob.data.materials.append(mat)

# Make sure it's actually shown as a wireframe
ob.show_wire = True

# Position and scale the grid
ob.location[0] = sizex/2.0 + xoffset
ob.location[1] = sizez/2.0*lstretchfac + zoffset 
ob.location[2] = sizey/2.0 + yoffset

ob.scale[0] = sizex/2.0
ob.scale[1] = sizez/2.0*lstretchfac
ob.scale[2] = sizey/2.0

# Deselect everything     
bpy.ops.object.select_all(action='DESELECT')

# Make unselectable
ob.hide_select = True



# GENERATE THE TICKS AND LABELS
# Get the minimum and maximum x and y values. We'll use these to figure out the tick interval later on. This doesn't really
# need to be a whole module for pixel values, but it's more convenient to keep the same structure as the WCS code.
def limits():
    global xoffset, sizex, yoffset, sizey, mode, zoffset, sizez, lstretchfac, regname, mat, scn, gstretchfac
    global math
    minlon = xoffset
    maxlon = xoffset + sizex
    
    minlat = yoffset
    maxlat = yoffset + sizey
    
    # If we're using an object, we need to account for stretching to get the true pixel values. These will be conveted back to
    # Blender positions where appropriate.
    if mode == 'Object':
        minchn = zoffset / gstretchfac
        maxchn = (zoffset + sizez) / gstretchfac
    # If we're using the whole cube, we shouldn't use the stretching because we'll have found the size of the cube directly.
    if mode == 'Cube':
        minchn = zoffset
        maxchn = (zoffset + sizez)
    # There's probably a way to make this more efficient but it's only done once so it's not worth expending any effort on.

    return minlon, maxlon, minlat, maxlat, minchn, maxchn


# Set the minor and major tick intervals in pixels. Use increments of 1, 5, 10, and 25 units.
# Try to have at least 2-3 major ticks but not more than 10, except in extremes.
# Max. possible cube size will be 2000 pixels on a side. The minimum is obviously 1.
def setticks(coordrange): 
    if coordrange > 1100:
        majstep = 500
        minstep = 100
        
    if (coordrange > 300) and (coordrange <= 1100):
        majstep = 100
        minstep = 25
        
    if (coordrange > 110) and (coordrange) <= 300:
        majstep = 50
        minstep = 10
        
    if (coordrange > 30) and (coordrange <= 110):
        majstep = 10
        minstep = 1
        
    if (coordrange > 5) and (coordrange <= 30):
        majstep = 5
        minstep = 1
        
    # I suppose for even smaller cubes we could set only the major ticks and make the minor ticks infinitely spaced... but 
    # realistically no-one's going to want even 5 pixel cubes anyway !
        
    return majstep, minstep


# Create lists of the tick values. Since we're working entirely in pixel coordinates, these can set the labels and the pixel
# positions.
def pixticklist(minpos, maxpos, posminstep, posmajstep):
    minticklist = []
    majticklist = []
    
    currentpos = minpos
    
    # Starting at the minimum tick position, increase by the step size and test each position to see if it's a minor or major
    # tick. Thus we create two lists of unique values.
    while currentpos <= maxpos:
        # Set tick type to be minor by default since that's what we rounded to to get the first value (and the check will 
        # remove it from the major list if necessary anyway)
        ticktype = 'Minor'
        
        # Round current position of nearest major value
        roundedpos = posmajstep * round(float(currentpos)/posmajstep)
        
        # If the actual and rounded positions agree (to within a high tolerance),then we know the current position is that of 
        # a major tick. Otherwise do nothing (since default type is minor).
        if abs(currentpos-roundedpos) <= (posminstep*0.001):
            ticktype = 'Major'
        
        # Now we round the current position to that of the nearest minor tick, to try and avoid problems with the WCS 
        # sexigesimal conversion when slightly below the true values (e.g. 28.999 becomes 28:00:00)
        croundedpos = posminstep * round(float(currentpos)/posminstep)  
        
        # Add the tick position to the appropriate list
        if ticktype == 'Major':
            majticklist.append(croundedpos)
        
        if ticktype == 'Minor':
            minticklist.append(croundedpos)
     
        # Go to the next tick. Use the rounded current position for extra safety
        currentpos = croundedpos + posminstep
               
    return minticklist, majticklist
    
    
# Draw the ticks as short lines
def drawticks(ticpixpos, coord, name, ticksize):
    global dmode
            
    for pixpos in ticpixpos:
        # Create a new mesh
        me = bpy.data.meshes.new(name)

        # Create a list of vertices and faces
        verts = []
        faces = []
        
        if coord == 'y':
            for i in range(len(ticpixpos)):
                # Do each axis plus extension, such that the extension is one higher in vertex index than its axial 
                # counterpart. This makes it very easy to join them up later.
                # Front left, extension
                verts.append((xoffset, zoffset, ticpixpos[i]))
                verts.append((xoffset-ticksize, zoffset, ticpixpos[i]))
                if dmode == '2D':
                    verts.append((xoffset, zoffset-ticksize, ticpixpos[i]))
                
                # Front right, extension
                verts.append((sizex+xoffset, zoffset, ticpixpos[i])) 
                verts.append((sizex+xoffset+ticksize, zoffset, ticpixpos[i]))
                if dmode == '2D':
                    verts.append((sizex+xoffset, zoffset-ticksize, ticpixpos[i]))
                
                # Back left, extension
                verts.append((xoffset, zoffset+(lstretchfac*sizez), ticpixpos[i]))
                verts.append((xoffset-ticksize, zoffset+(lstretchfac*sizez), ticpixpos[i]))
                if dmode == '2D':
                    verts.append((xoffset, zoffset+(lstretchfac*sizez)+ticksize, ticpixpos[i]))

                #Back right, extension
                verts.append((sizex+xoffset, zoffset+(lstretchfac*sizez), ticpixpos[i]))
                verts.append((sizex+xoffset+ticksize, zoffset+(lstretchfac*sizez), ticpixpos[i]))
                if dmode == '2D':
                    verts.append((sizex+xoffset, zoffset+(lstretchfac*sizez)+ticksize, ticpixpos[i]))
 
 
        # For z, we have the unique possibility that the channel values provided are not equal to the pixel positions, so we 
        # account for any stretching that was applied.
        if coord == 'z':
            for i in range(len(ticpixpos)):
                tpos = ticpixpos[i] * gstretchfac

                # Bottom left, extension
                verts.append((xoffset, tpos, yoffset))
                verts.append((xoffset-ticksize, tpos, yoffset))
                if dmode == '2D':
                    verts.append((xoffset,tpos,yoffset-ticksize))
                
                # Bottom right, extension
                verts.append((sizex+xoffset, tpos, yoffset)) 
                verts.append((sizex+xoffset+ticksize, tpos, yoffset))
                if dmode == '2D':
                    verts.append((sizex+xoffset,tpos,yoffset-ticksize))
                
                # Top left, extension
                verts.append((xoffset, tpos, sizey+yoffset))
                verts.append((xoffset-ticksize, tpos, sizey+yoffset))
                if dmode == '2D':
                    verts.append((xoffset,tpos,sizey+yoffset+ticksize))
                
                # Top right, extension
                verts.append((sizex+xoffset, tpos, sizey+yoffset))
                verts.append((sizex+xoffset+ticksize, tpos, sizey+yoffset))
                if dmode == '2D':
                    verts.append((sizex+xoffset,tpos,sizey+yoffset+ticksize))

    
        if coord == 'x':
            for i in range(len(ticpixpos)):

                # Front bottom, extension
                verts.append((ticpixpos[i], zoffset, yoffset))
                verts.append((ticpixpos[i], zoffset, yoffset-ticksize))
                if dmode == '2D':
                    verts.append((ticpixpos[i], zoffset-ticksize, yoffset))
                    
                # Front top, extension
                verts.append((ticpixpos[i], zoffset, sizey+yoffset))
                verts.append((ticpixpos[i], zoffset, sizey+yoffset+ticksize))
                if dmode == '2D':
                    verts.append((ticpixpos[i], zoffset-ticksize, sizey+yoffset))

                # Back bottom, extension
                verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac), yoffset))
                verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac), yoffset-ticksize))
                if dmode == '2D':
                    verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac)+ticksize, yoffset))
                
                #Back top, extension
                verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac), sizey+yoffset))
                verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac), sizey+yoffset+ticksize))
                if dmode == '2D':
                    verts.append((ticpixpos[i], zoffset+(sizez*lstretchfac)+ticksize, sizey+yoffset))               
            
            
    # Now create the faces. The extension vertex is always one high than its axial counterpart.
    i = 0   # Vertex index
    while i < len(verts)-2:
        faces.append([i,i+1])
        # In 3D mode, no more faces to add, just go on to the next vertex
        if dmode == '3D':
            i = i + 2
        # In 2D mode, add the additional face and skip one extra vertex
        if dmode == '2D':
            faces.append([i,i+2])
            i = i + 3
                    
    # Create the mesh. Syntax is verts list, edge list, face list        
    me.from_pydata(verts, [], faces)
  
    # Create the object
    ob = bpy.data.objects.new(regname+name, me)
    
    # Give it the white wireframe material we retrieved/created earlier
    ob.data.materials.append(mat)
    
    # Make sure the object is displayed in realtime as a wireframe
    ob.show_wire = True
        
    # Link the object to the scene
    scn.objects.link(ob)
    
    # Make unselectable
    ob.hide_select = True


# Add the tick labels
# Requires : list of pixel positions, coordinate type, major tick size, name of input region
# Note the need for consistent scaling of the labels forces the structure to be a little weird here. Initial positions are set 
# in a simple way, which are then corrected once the correct scaling is determined. By convention, scaling is set based on the
# RA (x) pixels, as in the sexigesimal system these are inevitably the closest together.
def addlabels(ticpixpos,coord,mjtksz,thisregname):
    global mathutils
    
    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')  
      
    # Create or retrieve the text material
    if bpy.data.materials.get('AxesSolid') is not None:
        mat = bpy.data.materials['AxesSolid']
    else:
        mat = bpy.data.materials.new(name='AxesSolid')
        mat.use_shadeless = True
        mat.diffuse_color = bpy.data.scenes['Blender Data'].figures_props.axes_colour
    
    
    # Set position and name       
    for i in range(len(ticpixpos)):     
        wcs = str(round(ticpixpos[i]))
        # Set conditions for RA
        if coord == 'x':
            xpix = ticpixpos[i]
            ypix = yoffset
            labnameprefix = str(thisregname)+'xLabel_'
            
        # Set conditions for Dec
        if coord == 'y':
            xpix = xoffset
            ypix = ticpixpos[i]
            labnameprefix = str(thisregname)+'yLabel_'
            
        # Set conditions for Vel
        if coord == 'z':
            xpix = xoffset
            ypix = yoffset
            labnameprefix = str(thisregname)+'zLabel_'
            # The z-pixel is set later, though in principle it could be done here    
        
 
        # Create the label as a font object
        NewFontOb = bpy.data.curves.new(type="FONT",name=labnameprefix+str(i).zfill(3))
        NewLabelOb = bpy.data.objects.new(labnameprefix+str(i).zfill(3),NewFontOb)
        NewLabelOb.data.body = wcs          # Set the text displayed
        # Set a placeholder initial position - will correct this later
        NewLabelOb.location = (xpix,0,ypix)
        
        # Object must be selected and linked to scene now, as we need to set its origin in order to properly set its position
        NewLabelOb.select = True
        scn.objects.link(NewLabelOb)
        
        
        # RA ticks are created at the correct x position - we just need to make a few adjustements for aesthetics. We'll do 
        # the declination ticks a bit later.
        if coord == 'x':
            # Centre on object geometry so we can scale it up after setting its position
            bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY')
        
            # Now we can shift it to be centred on the tick
            delta = NewLabelOb.location[0] - xpix
            NewLabelOb.location[0] = NewLabelOb.location[0] - delta
                  
        # Set the rotation
        NewLabelOb.rotation_euler[0] = math.radians(90.0)
        
        # Make them white
        NewLabelOb.data.materials.append(mat)
        
                   
        # In the case of declination, we can already set the scale by using the RA labels (which should have already been 
        # created), or a default based on tick interval size.
        if coord == 'y':
            # First try and get the scale of the first RA label, which should always exist
            reflabobname = str(thisregname)+'xLabel_000'
            if bpy.data.objects.get(reflabobname) is not None:
                decscale = bpy.data.objects[reflabobname].scale[0]
            # Just in case it doesn't, set the default scale to be small enough that the ticks can't overlap vertically
            if bpy.data.objects.get(reflabobname) is None:
                decscale = (sizey/2.0)/float(len(ticpixpos))
            # Apply the scaling
            NewLabelOb.scale = ((decscale, decscale, decscale))
            
            # Centre on object geometry so we can scale it up after setting its position
            bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY')
                        
            # Now we've set the scale, we can shift the position according to the true dimensions.
            # First shift horizontally. Due to the font, the text may not start at exactly the position of its origin, so move
            # it by a bit more than its actual size plus the tick size.
            decxsize = NewLabelOb.dimensions[0]
            NewLabelOb.location[0] = NewLabelOb.location[0] - (decxsize*1.2) - (mjtksz*1.2)
            
            # Next shift vertically
            NewLabelOb.location[2] = NewLabelOb.location[2] - (NewLabelOb.dimensions[1]/2.0)
    
            # And adjust the channel positions
            NewLabelOb.location[1] = zoffset
            
            
        # Similarly for the velocity channels we can use the already-set RA scaling or a default value
        if coord == 'z':
            # First try and get the scale of the first RA label, which should always exist
            reflabobname = str(thisregname)+'xLabel_000'
            if bpy.data.objects.get(reflabobname) is not None:
                velscale = bpy.data.objects[reflabobname].scale[0]
            # Just in case it doesn't, set the default scale to be small enough that the ticks can't overlap vertically
            if bpy.data.objects.get(reflabobname) is None:
                # There should always be at least two declination ticks
                vel = (sizez/2.0)/float(len(ticpixpos))
            # Apply the scaling
            NewLabelOb.scale = ((velscale, velscale, velscale))
            
            # Reset the object origin to its centre (needed to adjust the x position)
            bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY')           
            
            # Now we've set the scale, we can shift the position according to the true dimensions.
            # First shift horizontally, by the object size + slightly more than the tick size
            velxsize = NewLabelOb.dimensions[0]
            NewLabelOb.location[0] = NewLabelOb.location[0] - (velxsize*1.2) - (mjtksz*1.2)
            
            # Next shift vertically
            NewLabelOb.location[2] = yoffset
    
            # And adjust the channel positions
            NewLabelOb.location[1] = ticpixpos[i] * gstretchfac
            
            # Set the rotation back to zero (set to 90 for both X and Y)
            NewLabelOb.rotation_euler[0] = math.radians(0.0)
                  
    
    # For RA, we set the scale so the labels will be a sensible distance apart
    if coord == 'x':
        # Since all RA labels have now been created, we can set their size and adjust their vertical position.
        # Key difference between WCS and pixels : in the case of WCS, all RA labels will have very similar sizes, i.e. 
        # HH:MM:SS is the same length at all positions, but with pixels, at the origin the size will be much smaller than the 
        # others, e.g. 0 versus 2000.
        # If there's only one pixel then we have to use the first one (but scaling doesn't matter much there anyway), but if 
        # there are more, use the second.
                
        # In the unlikely event that there's only one label, use the whole cube as the interval size and to determine the 
        # scaling
        if len(ticpixpos) == 1:
            reflab = bpy.data.objects[str(thisregname)+'xLabel_000']
            intsize = sizex         
                     
        # As long as there are at least two labels, use the interval between them to set their scale
        if len(ticpixpos) >=2:
            reflab = bpy.data.objects[str(thisregname)+'xLabel_001'] 
            xtruesize = reflab.dimensions[0]
            intsize = bpy.data.objects[str(thisregname)+'xLabel_001'].location[0] - bpy.data.objects[str(thisregname)+'xLabel_000'].location[0]
          
        # Force the interval to be positive, just to be on the safe side    
        intsize = abs(intsize)
        
        # Set the scale so that two full labels could fit in between each other        
        obscale = intsize/(4.0*xtruesize)
               
        
        # Now go through each label and adjust their size and position             
        for i in range(len(ticpixpos)):
            ob = bpy.data.objects[str(thisregname)+'xLabel_'+str(i).zfill(3)]
            ob.scale = ((obscale,obscale,obscale))               
                
            ob.location[2] = yoffset -mjtksz - (ob.scale[1]/2.0)
                
            # Adjust the channel positions
            ob.location[1] = zoffset
            
        # We can also set the GUI value for the axes scaling :
        AP.axscale = obscale

    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')
    
    
    # In 2D mode, we need to create copies of all the labels rotated by 90 degrees, so that they'll be visible from all 
    # projections
    if dmode == '2D':     
        # Go through all objects and get those of the correct name
        for ob in bpy.data.objects:
            if (thisregname in ob.name) and (coord in ob.name) and ('Label' in ob.name):
                ob.select = True
        
        # Duplicate all selected objects. Also deselects the originals and selects the duplicates   
        bpy.ops.object.duplicate()
        
        # Go through all duplicated objects, rename them and set their rotation
        for ob in bpy.context.selected_objects:
            oldname = ob.name
            nameprefix = oldname.split('.001')[0]
            newname = nameprefix+'_dup'      
            ob.name = newname
            
            # Rotate around the front lower left point of the object. Code to rotate around arbitrary points without parents 
            # found on the internet.
            # https://blenderartists.org/t/rotate-around-pivot-point-w-out-parenting-or-using-constraints-python-script/610342
            if coord == 'x':
                axis = 'X'
                angle = -90.0
            if coord == 'y':
                axis = 'Z'
                angle = 90.0
            # Velocity cannot be rotated in the same way as it's set at a different orientation for readability. Do this 
            # manually.
            if coord == 'z':
                axis = 'Y'
                angle = 0.0 # Ensures the code doesn't complain or do anything
                # Manually alter what needs altering
                ob.rotation_euler[0] = math.radians(90.0)
                ob.rotation_euler[2] = math.radians(90.0)
                ob.location[2] = yoffset - (mjtksz*1.2) - (ob.dimensions[1]/2.0)
                # To set the position we need to know the object number to get the original tick positon, accounting for 
                # stretching
                # Although different naming schemes are used depending on whether the axes are for the whole cube or a region, 
                # the label number is always after the last underscore before the dup suffix
                obnamesplit = ob.name.split('_')
                obn = int(obnamesplit[len(obnamesplit)-2])   # Array length counts from 1, plus _dup at end              
                ob.location[1] = ticpixpos[obn]* gstretchfac
                # For aesthetics, ensure labels are at x = 0
                ob.location[0] = xoffset
                
            R = mathutils.Matrix.Rotation(math.radians(angle), 4, axis)
            T = mathutils.Matrix.Translation([xoffset,zoffset,yoffset])
            M = T * R * T.inverted()
            ob.location = M * ob.location
            ob.rotation_euler.rotate(M)
            

# Set the origin positions of the RA, Dec and Velocity ticks which exist
def setorigins():    
    # Deselect everything     
    bpy.ops.object.select_all(action='DESELECT')
    
    # Set the scaling parameter we'll use in the GUI, if found
    labelscal = None
    # Scale for all labels in all axes is the same, so try and get values for scale[0] for all the axes objects and use the 
    # last one found 

    # Each label has certain idiosyncrasies in position which must be accounted for individually. Note that rotation means we 
    # sometimes mix the axes for position and size, which is confusing but correct !
    prefix = [regname+'xLabel', regname+'yLabel', regname+'zLabel']
    for labelname in prefix:      
        for ob in bpy.data.objects:
            if labelname in ob.name:
                ob.hide_select = False
                ob.select = True
                # X ticks - origin should be at upper centre
                if 'xLabel' in labelname:
                    if '_dup' not in ob.name:
                        obxc = ob.location[0]
                        obyc = ob.location[1] 
                        obzc = ob.location[2] + (ob.dimensions[1]/2.0)
                    if '_dup' in ob.name:
                        obxc = ob.location[0]
                        obyc = ob.location[1] + (ob.dimensions[1]/2.0)
                        obzc = ob.location[2]
                                                                        
                # Y ticks - origin should be at right centre
                if 'yLabel' in labelname:
                    if '_dup' not in ob.name:
                        obxc = ob.location[0] + (ob.dimensions[0]/2.0)
                        obyc = ob.location[1] + (ob.dimensions[1]/2.0)
                        obzc = ob.location[2]
                    if '_dup' in ob.name:
                        obxc = ob.location[0]
                        obyc = ob.location[1] + (ob.dimensions[0]/2.0)
                        obzc = ob.location[2] + (ob.dimensions[2]/2.0)                         
                    
                # Z ticks - origin should be at right centre
                if 'zLabel' in labelname:
                    if '_dup' not in ob.name:
                        obxc = ob.location[0] + (ob.dimensions[0]/2.0)
                        obyc = ob.location[1] 
                        obzc = ob.location[2] + (ob.dimensions[1]/2.0)
                    if '_dup' in ob.name:
                        obxc = ob.location[0]
                        obyc = ob.location[1]
                        obzc = ob.location[2] + (ob.dimensions[1]/2.0)                                       
                                   
                # Reposition the 3D cursor
                bpy.context.scene.cursor_location = Vector((obxc, obyc, obzc))
          
                # Set the object origin to the cursor position
                bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
                
                bpy.context.scene.update()
                
                # Have to unselect object to prevent the origin operator acting on others in the next loop
                ob.select = False
                
           
# MAIN TICK CREATION CODE
# Get the limits of the world coordinates
minlon, maxlon, minlat, maxlat, minchn, maxchn = limits()

# Set the coordinate range for each axis
rarange  = maxlon-minlon
decrange = maxlat-minlat 
chnrange = maxchn-minchn

# Calculate the minimum and minor tick intervals for each axis
ramajstep,  raminstep  = setticks(rarange)
decmajstep ,decminstep = setticks(decrange)
chnmajstep, chnminstep = setticks(chnrange)

# Set the position of the first ticks for each axis. This is done by rounding the actual minmum value to the nearest minor 
# tick interval.
mindec = decminstep * math.ceil(float(minlat)/decminstep)
minra  = raminstep * math.ceil(float(minlon)/raminstep)
minchn = chnminstep * math.ceil(float(minchn)/chnminstep)

# Create lists of the pixel positions for the minor and major ticks for each axis
# RA positions have been calculated using correct (equatorial time) values. We now need to convert these back into decimal 
# degrees as that's what astropy uses.
raminticks, ramajticks   = pixticklist(minra, maxlon, raminstep, ramajstep)
decminticks, decmajticks = pixticklist(mindec, maxlat, decminstep, decmajstep)
chnminticks, chnmajticks = pixticklist(minchn, maxchn, chnminstep, chnmajstep)

# Major tick size. Based on pixel positions in all three dimensions.
mjtksz = max(sizex,sizey,sizez*lstretchfac)
mjtksz = mjtksz*0.02    # 2% of maximum axis length seems to give nice results

# Minor tick size
mntksiz = mjtksz*0.5

# Draw minor and major declination ticks
drawticks(decminticks, 'y', 'YMinorTicks', mntksiz)
drawticks(decmajticks, 'y', 'YMajorTicks', mjtksz)

# Draw minor and major right ascension ticks
drawticks(raminticks, 'x', 'XMinorTicks', mntksiz)
drawticks(ramajticks, 'x', 'XMajorTicks', mjtksz)

# Draw minor and major velocity ticks
drawticks(chnminticks, 'z', 'ZMinorTicks', mntksiz)
drawticks(chnmajticks, 'z', 'ZMajorTicks', mjtksz)

# Add the text labels. Syntax : list of pixel positions, coordinate type, major tick size, name of input region
addlabels(ramajticks,'x',mjtksz,regname)
addlabels(decmajticks,'y',mjtksz,regname)
addlabels(chnmajticks,'z',mjtksz,regname)

# Set the origins of the labels (does all axes)
setorigins()

# Set the GUI text scale parameter. Update function is disabled so all this will do is alter the GUI
AP.fscale = mjtksz

# Deselect everything and make all labels unselectable
bpy.ops.object.select_all(action='DESELECT')
for ob in bpy.data.objects:
    if 'Label' in ob.name:
        ob.hide_select = True
# Ticks and outline mesh already unselectable - can't make labels unselectable until now because the duplication operation 
# requires selecting them

# Close the FITS file
fitsfile.close()

# Restore the font scaling update function
CP.doupdatescales = True

# Similarly for the whole cube
AP.dorescale = True

# Restore the cursor to its original position
bpy.context.scene.cursor_location = oldcpos
bpy.context.scene.update()