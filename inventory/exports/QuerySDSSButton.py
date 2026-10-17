# Query the SDSS using the coordinates of the selected regions, opening the result in a web browser

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal scripts imported as functions
import GetWCSCoordType
imp.reload(GetWCSCoordType)
from GetWCSCoordType import getcoordsystype

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

# Get list of selected regions
reglist = selectedregions()

# Get initial cursor position, so we can reset it when we're done
for thing in bpy.context.window.screen.areas:
    if thing.type == 'VIEW_3D':
        space = thing 
        
ocx = space.spaces[0].cursor_location[0]
ocy = space.spaces[0].cursor_location[1]
ocz = space.spaces[0].cursor_location[2]
        
# Array to hold the HTML code for each object
htmllines = []

       
# If no regions are selected, all we need is the cursor WCS. 
useregions = True
if len(reglist) == 0:
    print('No regions selected, using cursor coordinates...')
    nregs = 1
    useregions = False
    
if useregions == True:
    nregs = len(reglist)
    
# Print starting message if using multiple regions
if nregs > 1:
    print('Generating HTML SDSS query file...')

# Go through list of objects
for i in range(nregs):
    if useregions == False:
        # Set "object" position to be that of the cursor
        ox = ocx
        oy = ocy
        oz = ocz
        # Set "object" size to be dummy values, they won't actually be used
        osx = 1.0
        osy = 1.0
        osz = 1.0
        wx = 1.0
        wy = 1.0
        
    # Otherwise get pixel coordinates of object
    if useregions == True:   
        ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(reglist[i])
 
    # Get the world coordinates of the object. First set the cursor to the object position. No need to worry about Z/Y order
    # or stetching here - that's all handled by the WhereAmI script
    space.spaces[0].cursor_location[0] = ox 
    space.spaces[0].cursor_location[1] = oy 
    space.spaces[0].cursor_location[2] = oz
    
    # We can now use WhereAmI to find the world coordinates of the cursor, i.e. the current object
    exec(bpy.data.texts['WhereAmI.py'].as_string())
        
    # Now we do the trival conversion of sexigesimal to decimal
    AP = bpy.data.scenes['Blender Data'].analysis_props

    decmra  = AP.ralon
    decmdec = AP.dclat
    
    
    # We also need to check what coordinate system we're using. If equatorial, we can use the values as they are.
    # But if galactic, we need to convert to equatorial for the SDSS query to work.
    # Open the FITS header to get the coordinate type. Default to unknown.
    
    # Call the function to get the spatial coordinate system from the FITS header file
    coordtype = getcoordsystype()
    
    if coordtype == 'GALACTIC':
        # Convert to astropy's internal coordinate format
        galactic_coord = SkyCoord(l=decmra*u.degree, b=decmdec*u.degree, frame='galactic')

        # Now convert that to equatorial
        equatorial_coord = galactic_coord.icrs
        
        # Finally we can extract the values in decimal degrees of arc
        decmra  = equatorial_coord.ra.value
        decmdec = equatorial_coord.dec.value
        
    # Now just warn the user if the coordinates are unknown :
    if coordtype == 'UNKNOWN':
        popup('COORDINATE ERROR', 'Unsupported coordinate system, see console for details !') 
        print('ERROR - Unknown or unsupported world coordinate system ! SDSS requires equatorial WCS.')
        print('(Galactic coordinates can be converted to equatorial, but image alignment will not be correct.)')
        
    # And similarly if using galactic coordinates :
    if coordtype == 'GALACTIC':
        print('Galactic coordinates : warning, SDSS image orientation may not align with data cube !')
        print('The centre of the image in the SDSS will be at the correct position, but everything else should be considered unreliable.')
        
    
    if coordtype == 'EQUATORIAL' or coordtype == 'GALACTIC':
        # Set default pixel resolution (arcseconds per pixel) to the SDSS native value. This will be adjusted later if it 
        # would make the image exceed the maximum dimensions the SDSS permits
        pres = 0.4 
        
        # DETERMINE THE FIELD OF VIEW. As with the maps, do this by checking the coordinates of the edges of the object.
        # Sky curvature means the image of a square region will not necessarily also be square.
        # The (default) actual resolution we'll use from the SDSS iself, in arcseconds. We may have to alter this later if the
        # image size will exceed the SDSS's limit                 
        # BUT if not 0, just use the user-specified value (converting to arcseconds) for both axes
        if AP.ned_fov != 0:
            fovra = AP.ned_fov * 60.0
            fovdc = AP.ned_fov * 60.0
        
        # If zero and not using regions, use a sensible default (3')
        if AP.ned_fov == 0.0 and useregions == False:
            fovra = 180.0
            fovdc = 180.0   

        # If zero and using regions, use the object size
        if AP.ned_fov == 0.0 and useregions == True:                                         
            # If using the object size, get the size in arcseconds along both axes
            # Position the cursor at one side of the region along its x-axis
            space.spaces[0].cursor_location[0] = ox - (osx/2.0)
            # Get the current WCS, set in the GUI
            exec(bpy.data.texts['WhereAmI.py'].as_string())
            
            # Get the decimal coordinate value
            decmramin  = AP.ralon
                
            # Repeat on the other side
            space.spaces[0].cursor_location[0] = ox + (osx/2.0)
            exec(bpy.data.texts['WhereAmI.py'].as_string())               
            decmramax  = AP.ralon
                
            # Convert the RA range to arcseconds
            fovra = abs(decmramax-decmramin)*3600.0
                
            # Reset cursor x position (to the object being examined)
            space.spaces[0].cursor_location[0] = ox
                
                
            # Same procedure for declination
            space.spaces[0].cursor_location[2] = oz - (osz/2.0)
            exec(bpy.data.texts['WhereAmI.py'].as_string())
            decmdecmin = AP.dclat

            space.spaces[0].cursor_location[2] = oz + (osz/2.0)
            exec(bpy.data.texts['WhereAmI.py'].as_string())
            decmdecmax = AP.dclat
                                    
            fovdc = abs(decmdecmax-decmdecmin)*3600.0
      
        # Resolution = spatial size / no. pixels, so calculate maximum dimensions of both axes, in pixels, at standard 
        # resolution
        maxp = max(fovra/pres,fovdc/pres)

        # If, to span the FOV with the specified resolution, the image would need to be bigger than the specified maximum, we
        # have to recalculate resolution
        if (maxp > 2048):
            pres = max(fovra,fovdc)/2048.0
                                                                
        # Image size in pixels :
        width  = int(fovra/pres)
        height = int(fovdc/pres)
        
        # Set URL
        url = 'http://skyserver.sdss.org/dr16/en/tools/chart/image.aspx?ra='+str(decmra)+'&dec='+str(decmdec)+'8&width='+str(width)+'&height='+str(height)+'&scale='+str(pres)            
        
        # If we have a single object (or we're not using regions at all) then just open a web browser
        if len(reglist) == 1 or useregions == False:
            webbrowser.open(url)
            
        # If we have multiple objects, generate an HTML list
        if len(reglist) > 1:
            htmllines.append(str('<a href="')+str(url)+str('">')+str(reglist[i].name)+str('  </a>  <br/>'))
   
        # Ideally, order the list so the regions are sequential by name !         
    
    
# If we created an HTML array, write it to a file (htmllines variable exists as an empty list by default)
if len(htmllines) > 1:
    sdssfile = open('SDSSQuery.html','w')
    for thing in htmllines:
        sdssfile.write(thing+'\n')
    sdssfile.close()

    # Now open the HTML file in the default browser       
    webbrowser.open('file://' + os.path.realpath('SDSSQuery.html'))      

  
# Restore cursor position
space.spaces[0].cursor_location[0] = ocx
space.spaces[0].cursor_location[1] = ocy
space.spaces[0].cursor_location[2] = ocz 

# Print finished message if using multiple regions
if nregs > 1:
    print('Done !')

# OLD SDSS QUERY. Only difference is http not https, but doesn't automatically redire        
# http://skyserver.sdss.org/dr16/en/tools/chart/image.aspx?ra=179.68929&dec=-0.45438&width=512&height=512&scale=0.4
