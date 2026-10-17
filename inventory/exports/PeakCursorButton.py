# Position the cursor at the peak pixel value along the nearest major axis to the current viewing angle

# Script executed by : FRELLEDAnalysis.py

import bpy 

# Internal scripts imported as functions
import GetStretch
imp.reload(GetStretch)
from GetStretch import getstretch

import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import PopUpError
imp.reload(PopUpError)
from PopUpError import popup
from PopUpError import popupinfo

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props


# Error check variable for the cursor's position
cursorerror = None

# First we get the projection to examine, based on the current visible layer
scn = bpy.context.scene
mode = scn.name

# There's a small chance the user will have rotated the view to the position where no projection is visible, in which case
# this script can't operate (deprecated - this is now solved, but no harm in keeping this in either)
projection = None

if bpy.data.scenes[mode].layers[0] or bpy.data.scenes[mode].layers[10] == True:
    projection = 'XY'
if bpy.data.scenes[mode].layers[1] or bpy.data.scenes[mode].layers[11] == True:
    projection = 'XZ'
if bpy.data.scenes[mode].layers[2] or bpy.data.scenes[mode].layers[12] == True:
    projection = 'ZY'  

if projection == None:
    print('Aargh ! It seems that no data is actually visible. Please rotate the view slightly until you see something.')
    popup('No data visible, please rotate the view slightly and try again', "No data visible !")

if projection != None:
    # Get the dimensions of the FITS file (should make this more robust by checking the header file exists)
    fitsheadname = getheadername()
    fitshead = open(fitsheadname,'r')
    # The NAXIS parameters will ALWAYS be in the FITS header. If they're not, the script would have crashed long before now !
    for line in fitshead:
        if 'NAXIS1' in line:
            sizex = float(line.split('=')[1])
        if 'NAXIS2' in line:
            sizey = float(line.split('=')[1])    
        if 'NAXIS3' in line:
            sizez = float(line.split('=')[1])
    fitshead.close()
   
    # Possibility that the data will be stetched in velocity, meaning we need to account for this when positioning the cursor
    # Also get the y-axis for good measure
    stretchfac = getstretch('onlystretch')
    
    # Get the current cursor position, as we need to know the position in the plane of the view
    for thing in bpy.context.window.screen.areas:
        if thing.type == 'VIEW_3D':
            space = thing 
    cpos = space.spaces[0].cursor_location

    # Need to use integers for pixel positions. Rounding errors don't matter here since this doesn't need to be precise
    cx = int(cpos[0])
    cy = int(cpos[2])
    cz = int(cpos[1] / stretchfac)   # Easier to use the position in the original data than the the displayed value
    
    # Access the FITS file data
    FitsFile = pyfits.open(AP.analysis_fullfilename)
    image = FitsFile[0].data
		
    if projection == 'XY':
        # If outside the image, just send the cursor coordinates back
        if (cx < 0) or (cx > sizex) or (cy < 0) or (cy > sizey):
            print('Cursor is outside XY image !')
            print('Make sure all necessary projections loaded.')
            cursorerror = 'You\'re attempting to set the cursor to the peak value along the line of sight in the XY projection, but the cursor is currently outside the data in this direction'
            
        # If inside the image, find the peak along the z axis	
        if (cx > 0) and (cx < sizex) and (cy > 0) and (cy < sizey):
            imcol = image[:,cy,cx]
            zp = numpy.where(imcol >= numpy.nanmax(imcol))[0][0]
            # Set the cursor z pixel, accounting for stretching in the display. No need to alter x or y position
            space.spaces[0].cursor_location[1] = zp * stretchfac
            
            # Set the GUI value as well
            AP.zz = zp
            
            # In 2D mode, we also need to change the current frame
            if bpy.context.scene.name == '2D':
                bpy.context.scene.frame_current = zp


    if projection == 'XZ':
        # If outside the image, just send the cursor coordinates back
        if (cx < 0) or (cx > sizex) or (cz < 0) or (cz > sizez):
            print('Cursor is outside XZ image !')
            print('Make sure all necessary projections loaded.')
            cursorerror = 'You\'re attempting to set the cursor to the peak value along the line of sight in the XZ projection, but the cursor is currently outside the data in this direction'
            
        # If inside the image, find the peak along the z axis	
        if (cx > 0) and (cx < sizex) and (cz > 0) and (cz < sizez):
            imcol = image[cz,:,cx]
            yp = numpy.where(imcol >= numpy.nanmax(imcol))[0][0]
            # Set the cursor z pixel, accounting for stretching in the display. No need to alter x or y position
            space.spaces[0].cursor_location[2] = yp
            
            # Set the GUI value as well
            AP.yy = yp
            
             # In 2D mode, we also need to change the current frame
            if bpy.context.scene.name == '2D':
                bpy.context.scene.frame_current = yp                   
     
            
    if projection == 'ZY':
        # If outside the image, just send the cursor coordinates back
        if (cz < 0) or (cz > sizez) or (cy < 0) or (cy > sizey):
            print('Cursor is outside ZY image !')
            print('Make sure all necessary projections loaded.')
            cursorerror = 'You\'re attempting to set the cursor to the peak value along the line of sight in the ZY projection, but the cursor is currently outside the data in this direction'
            
        # If inside the image, find the peak along the z axis	
        if (cz > 0) and (cz < sizez) and (cy > 0) and (cy < sizey):
            imcol = image[cz,cy,:]
            xp = numpy.where(imcol >= numpy.nanmax(imcol))[0][0]
            # Set the cursor z pixel, accounting for stretching in the display. No need to alter x or y position
            space.spaces[0].cursor_location[0] = xp 
            
            # Set the GUI value as well
            AP.xx = xp

            # In 2D mode, we also need to change the current frame
            if bpy.context.scene.name == '2D':
                bpy.context.scene.frame_current = xp                       


    FitsFile.close()
 
    # Show popup
    if cursorerror is not None:
        popup(cursorerror, "Cursor position error !")