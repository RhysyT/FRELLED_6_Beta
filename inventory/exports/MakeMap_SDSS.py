# Import SDSS maps. Unlike in earlier FRELLEDs, this uses hardcoded parameters for the SDSS (e.g. max pixel size 2048, 
# standard resolution 0.4 arcseconds), as these don't vary
# Operates on a single object set in the Analysis script

# Script executed by : GenerateRegionMapButton.py

import bpy
import imp

# Scripts imported as functions
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

import DecimalCoords
imp.reload(DecimalCoords)
from DecimalCoords import decmconvert

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props


# Get the object set in the Analysis script
thisob = bpy.data.objects[AP.regobaxes]

print('Loading SDSS image of',thisob.name)
# Get the Blender coordinates of the object. We want to ensure the map is placed at the centre of the object, at the back
ox, oy, oz, osx, osy, osz, wx, wy, wz = getregcoordsize(thisob)

# Get the world coordinates of the object. First set the cursor to the object position. No need to worry about Z/Y order or
# stretching here - that's all handled by the WhereAmI script
for thing in bpy.context.window.screen.areas:
    if thing.type == 'VIEW_3D':
        space = thing 

space.spaces[0].cursor_location[0] = ox 
space.spaces[0].cursor_location[1] = oy 
space.spaces[0].cursor_location[2] = oz 

# We can now use WhereAmI to find the world coordinates of the cursor, i.e. the current object
exec(bpy.data.texts['WhereAmI.py'].as_string())

# Get the decimal coordinate values
decmra  = AP.ralon
decmdec = AP.dclat

# Now we need the pixel scale of the FITS file shown in FRELLED
# First we get the scale in degrees, the standard header units
fitsheadname = getheadername()
fitshead = open(fitsheadname,'r')
# The FitsHeader contains the keywords in a standardised format, so we can be sure they exist
for line in fitshead:
    if 'CDELT1' in line:
        cdelt1 = float(line.split('=')[1])
    if 'CDELT2' in line:
        cdelt2 = float(line.split('=')[1])
fitshead.close()

# Only proceed if this is a proper WCS file
cerror = False
if cdelt1 == '9999.0' or cdelt2 == '9999.0':
    print('File has improper WCS ! Cannot retrieve SDSS data.')

    def ShowMessageBox(message = "", title = "Message Box", icon = 'INFO'):
        def draw(self, context):
            self.layout.label(message)

        bpy.context.window_manager.popup_menu(draw, title = title, icon = icon)
   
    # Syntax : message, title, error icon
    ShowMessageBox('ERROR : Coordinate system not found. Cannot access the SDSS coordinates.', "Coordinate error !", 'ERROR')

    cerror = True

if cerror == False:
    # Get the size of the image we need in arsceconds. This is done in a simple way, assuming that both the SDSS and FITS WCS
    # are linear.
    # This is likely only accurate for small sizes, but it's still useful.
    # First we get the resolution of the FITS file in arcseconds, the format the SDSS uses :
    res = abs(cdelt1) * 3600.0

    # Usually the FITS resolution will be the same in both axes, but not always !
    if (abs(abs(cdelt1) - abs(cdelt2)) > 2.8E-5):
        print('Oh noes ! Image has different resolutions along X and Y axes.')
        print('Using an average value, but it won\'t be very accurate.')
        res = ((cdelt1 + cdelt2)/2.0) * 3600.0


    # DETERMINE THE FIELD OF VIEW. As with the queries, do this by checking the coordinates of the edges of the object.
    # Sky curvature means the image of a square region will not necessarily also be square.
    # The (default) actual resolution we'll use from the SDSS iself, in arcseconds. We may have to alter this later if the
    # image size will exceed the SDSS's limit
    pres = 0.4
                      
    # If using the object size, get the size in arcseconds along both axes
    # Position the cursor at one side of the region along its x-axis
    space.spaces[0].cursor_location[0] = ox - (osx/2.0)
    # Get the current WCS
    exec(bpy.data.texts['WhereAmI.py'].as_string())
    # Get the decimal coordinate value
    decmramin  = AP.ralon

    # Repeat on the other side
    space.spaces[0].cursor_location[0] = ox + (osx/2.0)
    exec(bpy.data.texts['WhereAmI.py'].as_string())
    decmramax  = AP.ralon

    # Convert the RA range to arcseconds
    fovra = abs(decmramax-decmramin)*3600.0

    # Reset cursor x position
    space.spaces[0].cursor_location[0] = ox


    # Same procedure for declination
    space.spaces[0].cursor_location[2] = oz - (osz/2.0)
    exec(bpy.data.texts['WhereAmI.py'].as_string())
    decmdecmin = AP.dclat

    space.spaces[0].cursor_location[2] = oz + (osz/2.0)
    exec(bpy.data.texts['WhereAmI.py'].as_string())
    decmdecmax = AP.dclat

    fovdc = abs(decmdecmax-decmdecmin)*3600.0
  
    # Resolution = spatial size / no. pixels, so calculate maximum dimensions of both axes, in pixels, at standard resolution
    maxp = max(fovra/pres,fovdc/pres)

    # If, to span the FOV with the specified resolution, the image would need to be bigger than the specified maximum, we
    # have to recalculate resolution
    if (maxp > 2048):
        pres = max(fovra,fovdc)/2048.0
        
    # Image size in pixels :
    width  = int(fovra/pres)
    height = int(fovdc/pres)

    # Create a directory to hold the SDSS images if none exists
    if os.path.isdir('SDSS') == False:
        os.mkdir('SDSS')
        
    subdir = '/SDSS/'

    # Set the name of the file
    nameprefix = thisob.name.split('_Region')[0]
    imname = str(nameprefix)+'_RGB.jpg'
    # And the name of the object itself, and its material and texture
    mapname = str(nameprefix)+'_RGB'

    # Just in case something goes wrong with retreiving the image, remove exisitng image first - prevents it from being 
    # re-used incorrectly
    if os.path.exists(blenddir+subdir+str(imname)):
        os.remove(blenddir+subdir+str(imname))
        
    # Also try and remove the existing map object and its associated materials and textures (which are given the same name as
    # the object)
    if bpy.data.textures.get(mapname) is not None:
        oldtex = bpy.data.textures.get(mapname)
        oldtex.name = '*****'
    if bpy.data.materials.get(mapname) is not None:
        oldmat = bpy.data.materials.get(mapname)
        oldmat.name = '*****'
    if bpy.data.objects.get(mapname) is not None:
        oldmap = bpy.data.objects.get(mapname)
        oldmap.name = '*****'       
        # Remove the object from all the scenes it's linked to
        for objectscene in oldmap.users_scene:
            objectscene.objects.unlink(oldmap)
          
        
    # Now get the image    
    urlprefix = 'https://skyserver.sdss.org/dr16/SkyServerWS/ImgCutout/getjpeg?TaskName=Skyserver.Chart.Image&ra='
    url = str(urlprefix)+str(decmra)+'&dec='+str(decmdec)+'&width='+str(width)+'&height='+str(height)+'&scale='+str(pres)

    # Download the image to the SDSS directory
    urllib.request.urlretrieve(url, blenddir+'/SDSS/'+imname)

    # Set the image filename as a property, so the Analysis script can process it
    AP.mapimagefilename = blenddir+'/SDSS/'+str(imname)
