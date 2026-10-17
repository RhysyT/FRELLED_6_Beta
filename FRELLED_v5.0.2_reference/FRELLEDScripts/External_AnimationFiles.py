# External, standalone script for generating animation files for FRELLED. The user needs to provide the initial and final
# display parameters and the script will interpolate all the missing values.

# Usage :
# 1) Provide some basic settings for the script : command to start Blender, location of the FRELLED file, location to store 
# the rendered images, a few other options.
# 2) Set the display parameters for the initial and final frames, plus the number of frames. All values are heavily commented
# for the user (though it's strongly recommended to actually visualise at least one frame before rendering an animation !).
# The script will automatically interpolate all possible values for the intermediate frames.
# The syntax for each value is a pair : [First, Last]
# 3) Run the script. It will create all the needed animation files and then run FRELLED, which will automatically begin
# rendering the animation. The output is saved as a sequence of .PNG images.


import os

# *** START OF USER-DEFINED PARAMETERS ***
# SCRIPT PARAMETERS
# Command to start Blender - binary or executable file
# WSL (Windows Subsystem for Linux) users will need to provide the full (WINDOWS) path to the .exe file, NOT the path to the Linux
# binary ! For all other OSs just provide the usual form of the path. ALL USERS : PLEASE USE FORWARD SLASHES TO SEPARATE DIRECTORIES !
blendercommand = 'C:/Users/rhysy/Documents/Blender Files/Blender 2.79b/Blender2.79b.exe'

# Full path to the FRELLED.blend file to use. Ideally this should be a blank copy of the master FRELLED file along with the
# associated files and subdirectories. The FITS files to render should be in the same location
# Same rules for path structure as for the Blender binary file above
frelledfile = 'C:/Users/rhysy/Documents/Blender Files/FRELLED/FRELLEDBetaVersion7/FRELLED5_BetaV7a.blend'

# You can of course find the file paths above using any sort of file browser. You can also do so from within Blender. Open the FRELLED
# file you want, go to the Scripts window, and in the Python interpreter enter the following :
# bpy.app.binary_path
# bpy.data.filepath
# These will repectively give you the path to the Blender executable/binary file and the FRELLED.blend file you want to use. Copy and
# paste these to the paths above.

# If using WSL (Windows Subsystem for Linux), Python gets very confused about paths, so needs to convert back and forth between
# Windows and Linux path forms. Unless you're sure you're using WSL, leave this as False
useWSL = False

# Set whether you want to use a different FITS file for each frame. If so they must be named appropriately according to the
# frame, e.g. M33_001.fits, M33_002.fits, etc. If disabled, the same FITS file (first in the sequence) will be used for each
# frame
animatefits = False

# Whether to use camera movement or not. Camera animation can currently only be set within the FRELLED GUI and not via script
usecamera = False

# First frame number to animate
firstframe = 1

# Final frame number to animate
finalframe = 10

# Image size in pixels
Xpix = 1000
Ypix = 1000

# Whether or not to display axes for the data
showaxes = True

# Basic output file name. Can be in any directory. The actual output will be renamed according to the current frame, e.g.
# ...Render_001.png, Render_002.png, etc. Here it is set to use a subdirectory of the provided FRELLED file, but it is also
# possible to just enter an absolute path
outputimages = os.path.dirname(frelledfile)+'/Movie/Render.png'


# DISPLAY VALUES, ENTERED IN THE FORM [FIRST, LAST]
# Parameters which are not allowed to change are commented and entered as single entries

# Full path to the FITS file. Should be in the same directory as the FRELLED.blend file ! If using multiple files, just give
# the path to one of them and the script will work out the rest. MUST have ".fits" extension (case sensitive !). SINGLE ENTRY
fitsfilepath = os.path.dirname(frelledfile)+'/M33.fits'

# Whether to view the file in 2D or 3D mode. 2D mode not yet supported. SINGLE ENTRY
viewmode = '3D'

# Whether to use a 'linear' or 'logarithmic' colour transfer function (how the data value is mapped to colours). SINGLE ENTRY
ctftype = 'logarithmic'

# Colour scheme. Default 'jet' gives a nice rainbow. SINGLE ENTRY
colours = 'jet'
# Available options : gray, hot, cold, fire, red, yellow, green, cyan, purple, highcont, jet, RdBu, cool, RdYlBu, RdYlGn, Spectral,
# viridis, plasma, hsv, brg, gist_rainbow, rainbow, nipy_spectral, prism, Accent, PuOre, autumn
# See matplotlib colour reference : https://matplotlib.org/stable/gallery/color/colormap_reference.html

# Minimum data value, below which everything will be transparent. If the minimum value is greater than the maximum, the colour
# scheme will be reversed
datamin = [0.001, 0.01]

# Maximum data value, above which everything will have the maximum opacity value allowed (see below)
datamax = [0.1, 1.0]

# Maximum opacity. 0 = completely transparent, 1 = completely opaque. Each voxel's opacity is added to the rest along the line
# of sight, so it's generally a good idea to keep this value well below 1 to prevent everything becoming totally obscured
maxalpha = [0.1, 0.1]

# Transparency clipping value. Everything with opacity values below this will be clipped, which can be helpful in removing
# noise. This can usually be left at 0.0
clipalpha = [0.0, 0.0]

# Base RGB colour. Unless using a greyscale colour scheme, it's usually best to leave this at the default (white), otherwise 
# the results can be unpredictable
# Values correspond to R, G, B values in the range 0..1.
basergb = [[1.0,1.0,1.0], [1.0,1.0,1.0]]

# Whether or not to use a different transfer function for the colours and transparency. If enabled, options below set the data
# range used for the colours independently of the opacity. SINGLE ENTRY
diffcols = False

# If a different transfer function is used for the colours, set Whether to use a 'linear' or 'logarithmic' colour transfer 
# function (how the data value is mapped to colours). This means you can potentially have a different transfer function for
# colours and transparency. SINGLE ENTRY
diffctftype = 'logarithmic'

# If a different transfer function is used for the colours, set the minimum data value corresponding to the minimum colour.
# If diffcols is not enabled, this is ignored and the datmin value (above) is used instead
mindatacolour = [0.001, 0.01]

# Same for the maximum data value
maxdatacolour = [0.1, 1.0]

# Whether the colours and transparency should multiply or mix with the base values. Currently non-functional. SINGLE ENTRY
colmode = 'Multiply'

# Whether the data should be stretched such that the z-axs is shown as equal in size to the x-axis. For spectral line data this
# can be useful since there may be far fewer velocity channels than spatial pixels. SINGLE ENTRY
stretchcube = True

# Sparse sampling can greatly increase the rendering speed by only loading every nth slice. The sampling frequency is
# automatically adjusted to correspond to the shortest axis. Use 0 to disable, 1 to use the default, and higher values to
# decrease the sampling even further. This *usually* gives better visual results as well as speed. SINGLE ENTRY
dosparse = 1

# Optionally use an additional colour map on the z-axis of the cube. Can be useful in giving an extra visual depth clue. SINGLE ENTRY
dovelmap = False

# Z-axis colour scheme. Ignored if dovelmap == False. SINGLE ENTRY
velcols = 'jet'


# OPTIONAL MULTI-COMPONENT RENDERS (USING A SECOND FITS FILE)
# Enable the use of multi-component display, using a second FITS file either to determine the colour or rendered as a second
# volume. All further options are ignored if this is False. SINGLE ENTRY
usemulti = False

# Full path to the second FITS file
secondfitsfile = '/Users/FRELLED/SecondFitsFile.fits'

# Set how the second FITS file influences the display. Two different options :
# 1)'Colour' will use the first FITS file (set above) only to control the opacity, while the second controls only the colour
# (for example, in a simulation one might want to use density for the opacity but temperature for the colour).
# 2) 'Volume' renders the second FITS file as independent volumetric data overlaid on the first.
# In both cases the files should have identical dimensions. SINGLE ENTRY
multimode = 'Colour'

# Use a 'linear' or 'logarithmic' colour transfer function for the second FITS file. SINGLE ENTRY
secondctftype = 'linear'

# Colour scheme for the second FITS file. SINGLE ENTRY
secondcolours = 'jet'

# Minimum data value for the second FITS file
seconddatamin = [0.001, 0.01]

# Maximum data value for the second FITS file
seconddatamax = [0.1, 1.0]

# Whether to use a different colour/transparency scheme for the second FITS file, if using 'Volume' mode. SINGLE ENTRY
seconddiffcols = False

# Use a 'linear' or 'logarithmic' colour transfer function for the second FITS file colour component, if different to the
# transparency component. SINGLE ENTRY
secondctftype_col = 'linear'

# Minimum colour value for the second FITS file, if different to the transparency component
seconddatacolourmin = [0.001, 0.01]

# Maximum colour value for the second FITS file, if different to the transparency component
seconddatacolourmax = [0.1, 1.0]

# *** END OF USER-DEFINED PARAMETERS ***


# Convert a full Windows file path to a Linux directory, if using WSL (otherwise does no conversion)
def winfiletolinuxdir(fullwindowspath):
        if useWSL == True:
                windowsdir = os.path.dirname(fullwindowspath)
                genericdir = windowsdir.split(':/')[1]
                filedrive  = windowsdir.split(':/')[0].lower()
                linuxdir   = '/mnt/'+filedrive+'/'+genericdir
        if useWSL == False:
                linuxdir = fullwindowspath

        return linuxdir


# Go to the directory where the FRELLED.blend file is located (need to convert to Linux format)
os.chdir(winfiletolinuxdir(frelledfile))


# Check if the render directory exists and if not create it
if os.path.isdir(os.path.dirname(winfiletolinuxdir(outputimages))) == False:
        os.mkdir(os.path.dirname(winfiletolinuxdir(outputimages)))

# Check if the Animation directory exists and if not create it
if os.path.isdir('AnimationDisplayFiles') == False:
	os.mkdir('AnimationDisplayFiles')
	
# Open the AnimationControl file and write the header
animationfile = open(winfiletolinuxdir(frelledfile)+'/AnimationDisplayFiles/AnimationControl.txt','w')
animationfile.write('# List here all the display files to animate, or just "ANIMATION=OFF" to disable batch animation'+'\n')
animationfile.write('# Lines starting with "#" are treated as comments and ignored'+'\n')
animationfile.write('ANIMATION=ON'+'\n')


# Linear interpolation function
def interpolate(initial_value, final_value, start_frame, end_frame, curframe):
    start_frame = float(start_frame)
    end_frame = float(end_frame)
    n_frames = end_frame - start_frame
    curframe = float(curframe)
    
    if final_value != initial_value:
        value = (final_value - initial_value)/n_frames * (curframe - start_frame) + initial_value
    if final_value == initial_value:
        value = initial_value
    
    # Return value to 5 signficant figures
    return format(value,'.5g')



# Now we do the interpolation. Iterate over every frame, set each interpolatable parameter, and write the display
# file
print('Interpolating values...')

for frame in range(firstframe, finalframe+1):
        # Set the display type to use the current frame and save to the standard subdirectory. Creating a file in WSL must use the
        # Linux form of the path
        displayfile = open(winfiletolinuxdir(frelledfile)+'/AnimationDisplayFiles/'+'DisplayFile_'+str(frame).zfill(3)+'.txt','w')

        # Path to the FITS files must be in the original format, i.e. Windows format if using WSL
        if animatefits == False:
                fitsnameonly = os.path.basename(fitsfilepath)
                fitsdirectry = os.path.dirname(fitsfilepath)
                displayfile.write('Full FITS file = '+fitsdirectry+'/'+fitsnameonly+'\n')
                displayfile.write('FITS file name = '+fitsnameonly+'\n')
        
        if animatefits == True:
                fitsdir = os.path.dirname(fitsfilepath)
                fitsbasename = os.path.basename(fitsfilepath).split('.fits')[0]
                fitsrealname = fitsbasename+'_'+str(frame).zfill(3)+'.fits'
                displayfile.write('Full FITS file = '+str(os.path.join(fitsdir, fitsrealname))+'\n')
                displayfile.write('FITS file name = '+fitsrealname+'\n')
		
        if showaxes == True:
                displayfile.write('Hide main axes = False'+'\n')
        if showaxes == False:
                displayfile.write('Hide main axes = True'+'\n')        

        displayfile.write('Viewing mode = '+viewmode+'\n')  
    
        if ctftype == 'linear':
                displayfile.write('Logarithmic TTF = False'+'\n')
        if ctftype == 'logarithmic':
                displayfile.write('Logarithmic TTF = True'+'\n')
               
        displayfile.write('Colour scheme = '+colours+'\n')
    
        currentmindata = interpolate(datamin[0], datamin[1], firstframe, finalframe, frame)
        displayfile.write('Minimum data value = '+str(currentmindata)+'\n')
    
        currentmaxdata = interpolate(datamax[0], datamax[1], firstframe, finalframe, frame)
        displayfile.write('Maximum data value = '+str(currentmaxdata)+'\n')
    
        currentalpha = interpolate(maxalpha[0], maxalpha[1], firstframe, finalframe, frame)
        displayfile.write('Alpha = '+str(currentalpha)+'\n')
    
        currentclipalpha = interpolate(clipalpha[0], clipalpha[1], firstframe, finalframe, frame)
        displayfile.write('Clip alpha = '+str(currentclipalpha)+'\n')
    
        currentR = interpolate(basergb[0][0], basergb[1][0], firstframe, finalframe, frame)
        displayfile.write('Base R colour = '+str(currentR)+'\n')
    
        currentG = interpolate(basergb[0][1], basergb[1][1], firstframe, finalframe, frame)
        displayfile.write('Base G colour = '+str(currentG)+'\n')
    
        currentB = interpolate(basergb[0][2], basergb[1][2], firstframe, finalframe, frame)
        displayfile.write('Base B colour = '+str(currentB)+'\n') 
    
        # We have to write something for the export and import status of which projections from the cube to use, but in practise
        # these will be ignored - a special script is run to only load the current projection which would be most visible
        displayfile.write('Export XY = True'+'\n') 
        displayfile.write('Export XZ = True'+'\n') 
        displayfile.write('Export ZY = True'+'\n') 
        displayfile.write('Import XY = True'+'\n') 
        displayfile.write('Import XZ = True'+'\n') 
        displayfile.write('Import ZY = True'+'\n')   
        
        displayfile.write('Use different colour/transparency = '+str(diffcols)+'\n')
    
        if diffctftype == 'linear':
                displayfile.write('Log CTF = False'+'\n')
        if diffctftype == 'logarithmic':
                displayfile.write('Log CTF = True'+'\n')    
    
        currentmincol = interpolate(mindatacolour[0], mindatacolour[1], firstframe, finalframe, frame)
        displayfile.write('Minimum data colour value = '+str(currentmincol)+'\n')

        currentmaxcol = interpolate(maxdatacolour[0], maxdatacolour[1], firstframe, finalframe, frame)
        displayfile.write('Minimum data colour value = '+str(currentmaxcol)+'\n')
    
        displayfile.write('Colour mode = '+str(colmode)+'\n')
        displayfile.write('Stretch cube = '+str(stretchcube)+'\n')
        displayfile.write('Sparse sampling = '+str(dosparse)+'\n')
        displayfile.write('Use velocity map = '+str(dovelmap)+'\n')
        displayfile.write('Velocity colour scheme = '+velcols+'\n')
        displayfile.write('Use multi-component display = '+str(usemulti)+'\n')
        displayfile.write('Second FITS file name = '+str(secondfitsfile)+'\n')
        displayfile.write('Multi-component display mode = '+str(multimode)+'\n')
    
        if secondctftype == 'linear':
                displayfile.write('Logarithmic TF for second transparency component = False'+'\n')
        if secondctftype == 'logarithmic':
                displayfile.write('Logarithmic TF for second transparency component = True'+'\n')
        
        displayfile.write('Second FITS colour scheme = '+secondcolours+'\n')
    
        currentminsecdata = interpolate(seconddatamin[0], seconddatamin[1], firstframe, finalframe, frame)
        displayfile.write('Second FITS minimum data value = '+str(currentminsecdata)+'\n')
    
        currentmaxsecdata = interpolate(seconddatamax[0], seconddatamax[1], firstframe, finalframe, frame)
        displayfile.write('Second FITS maximum data value = '+str(currentmaxsecdata)+'\n')
    
        displayfile.write('Second FITS different colour/transparency = '+str(seconddiffcols)+'\n')
    
        if secondctftype_col == 'linear':
                displayfile.write('Second FITS log CTF = False'+'\n')

        if secondctftype_col == 'logarithmic':
                displayfile.write('Second FITS log CTF = True'+'\n')    
    
        currentminseccol = interpolate(seconddatacolourmin[0], seconddatacolourmin[1], firstframe, finalframe, frame)
        displayfile.write('Second FITS minimum data colour value = '+str(currentminseccol)+'\n')
    
        currentmaxseccol = interpolate(seconddatacolourmax[0], seconddatacolourmax[1], firstframe, finalframe, frame)
        displayfile.write('Second FITS minimum data colour value = '+str(currentmaxseccol)+'\n')
    
        displayfile.write('Current frame = '+str(frame)+'\n')

        thisoutputimage = os.path.basename(outputimages).split('.png')[0]+'_'+str(frame).zfill(3)+'.png'
        thisoutputdir = os.path.dirname(outputimages)
        thisoutput = os.path.join(thisoutputdir, thisoutputimage)
        displayfile.write('Render file path = '+str(thisoutput)+'\n')

        displayfile.write('Use camera rotation = '+str(usecamera)+'\n')
    
        # Write the name of the display file to the AnimationContol file
        animationfile.write('DisplayFile_'+str(frame).zfill(3)+'.txt'+'\n')
    
        displayfile.close()
        
            
        
animationfile.close()

print('Done !')


# Finally we can actually run Blender/FRELLED to do the animation.
# On WSL we HAVE to run Blender from the directory of its binary, rather than simply calling it via its command (if we don't do
# this, WSL garbles the path to the FRELLED.blend file so it won't work). This almost certainly isn't a problem in a standard OS,
# but doing it this way shouldn't cause any problems for them either

# Change directory to location of Blender
os.chdir(winfiletolinuxdir(blendercommand))

# Get the executable/binary file
blenderexe = os.path.basename(blendercommand)


rendercommand = './'+blenderexe+' "'+frelledfile+'"'

print('Beginning animation...')
os.system(rendercommand)

print('Done !')
