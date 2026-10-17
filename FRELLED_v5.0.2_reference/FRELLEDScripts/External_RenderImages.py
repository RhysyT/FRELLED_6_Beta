# Convert a cube to PNG images, using PIL instead of matplotlib.
# Must be run externally !  Uses the "parmap" module, which automatically handles using multiple arguments with multiprocessing, but cannot be
# used inside Blender.

# REFERENCE NOTE. The script proceeds in different ways depending on what sort of display mode the user wants, with a "usefile" check parameter
# that's not quite intuitive.
# Single-volume mode : "usefile" is always "primary", should be straightforward
# Multi-volume colour mode : "usefile" is again always "primary", but the alpha and colour maps are now extracted from the different files.
# Includes checks to ensure that if it should be processing the secondary file differently, it will do so despite apparently operating on the
# primary file
# Multi-volume volume mode : "usefile" can now be either "primary" or "secondary", with the different files processed separately.

import os
import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import numpy
from numpy import log10 as log10
try:
    import pyfits
except:
    from astropy.io import fits as pyfits
import glob
import math
import os
import sys
import time
import traceback
from sys import platform
import PIL
from PIL import Image
import shutil
import warnings
import parmap

# Numpy/matplotlib ignore bad values in the data correctly, but still complain a lot. Suppress the
# warning messages so as not to scare the user.
warnings.filterwarnings("ignore", message="invalid value")
warnings.filterwarnings("ignore", message="divide by zero")
warnings.filterwarnings("ignore", message="Invalid 'BLANK' keyword in header.")


def clearscreen():
    try:
        if platform == 'win32':
            os.system('cls')
        else:
            os.system('clear')
    finally:
        pass


# Change to directory where script is located
abspath = os.path.abspath(__file__)
dname = os.path.dirname(abspath)
maindir = dname.split('FRELLEDScripts')[0]
os.chdir(maindir)

#clearscreen()


# Read in all the operations from the file. "splitlines()[0]" avoids reading
# in line breaks
opfile = open('OperationsFile.txt','r')
filename = opfile.readline().splitlines()[0].split(' = ')[1]
viewmode = opfile.readline().splitlines()[0].split(' = ')[1]
uselogs = opfile.readline().splitlines()[0].split(' = ')[1]
main_colour_scheme = opfile.readline().splitlines()[0].split(' = ')[1]
displaymin = float(opfile.readline().splitlines()[0].split(' = ')[1])
displaymax = float(opfile.readline().splitlines()[0].split(' = ')[1])
export_xy = opfile.readline().splitlines()[0].split(' = ')[1]
export_xz = opfile.readline().splitlines()[0].split(' = ')[1]
export_zy = opfile.readline().splitlines()[0].split(' = ')[1]
diff_colours = opfile.readline().splitlines()[0].split(' = ')[1]
log_colours = opfile.readline().splitlines()[0].split(' = ')[1]
cdisplaymin = float(opfile.readline().splitlines()[0].split(' = ')[1])
cdisplaymax = float(opfile.readline().splitlines()[0].split(' = ')[1])
sparse_sample = opfile.readline().splitlines()[0].split(' = ')[1]
velocitymap = opfile.readline().splitlines()[0].split(' = ')[1]
velocity_col = opfile.readline().splitlines()[0].split(' = ')[1]
multi_component = opfile.readline().splitlines()[0].split(' = ')[1]
filename2 = opfile.readline().splitlines()[0].split(' = ')[1]
multivolume_type = opfile.readline().splitlines()[0].split(' = ')[1]
multivolume_uselogs = opfile.readline().splitlines()[0].split(' = ')[1]
multivolume_colours = opfile.readline().splitlines()[0].split(' = ')[1]
multivolume_datamin = float(opfile.readline().splitlines()[0].split(' = ')[1])
multivolume_datamax = float(opfile.readline().splitlines()[0].split(' = ')[1])
multivolume_diffcols = opfile.readline().splitlines()[0].split(' = ')[1]
multivolume_logcols = opfile.readline().splitlines()[0].split(' = ')[1]
multivolume_colmin= float(opfile.readline().splitlines()[0].split(' = ')[1])
multivolume_colmax = float(opfile.readline().splitlines()[0].split(' = ')[1])
DoMain = opfile.readline().splitlines()[0].split(' = ')[1]
DoSecond = opfile.readline().splitlines()[0].split(' = ')[1]

# Conver the boolean functions to true booleans
uselogs = True if uselogs == 'True' else False
export_xy = True if export_xy == 'True' else False
export_xz = True if export_xz == 'True' else False
export_zy = True if export_zy == 'True' else False
diff_colours = True if diff_colours == 'True' else False
log_colours = True if log_colours == 'True' else False
velocitymap = True if velocitymap == 'True' else False
multi_component = True if multi_component == 'True' else False
multivolume_uselogs = True if multivolume_uselogs == 'True' else False
multivolume_diffcols = True if multivolume_diffcols == 'True' else False
multivolume_logcols = True if multivolume_logcols == 'True' else False
DoMain  = True if DoMain == 'True' else False
DoSecond = True if DoSecond == 'True' else False

# We can now generate a list of projections to export.
projlist = []
if export_xy == True:
    projlist.append('XY')
if export_xz == True:
    projlist.append('XZ')
if export_zy == True:
    projlist.append('ZY')

             
# Set which maps to produce (FITS file and/or velocity maps)
# Product the main map if at least one projection is selected for export
if projlist != []:
    DoExport = True
if projlist == []:
    DoExport = False
DoVels = velocitymap

# Remove existing image directory, if we're going to be creating new images
# NOT A GOOD IDEA - WILL CAUSE PROBLEMS WHEN SWITCHING FROM 2D/3D MODE ! Better to let images be
# over-written. Check if this causes conflicts !
#if DoMain == True:
#    try:
#        shutil.rmtree('./'+proj)
#    except:
#        pass

# Create subdirectories to hold the files for the FITS images, if they don't already exist
for proj in projlist:
    if os.path.isdir('./'+proj) == False:
        os.system('mkdir '+proj)
        

# Remove the existing velocity maps if necessary
#if DoVels == True:
#    try:
#        shutil.rmtree('./VelMaps')
#    except:
#        pass

# Create subdirectory for velocity maps, if needed
if os.path.isdir('./VelMaps') == False and DoVels == True:
    os.system('mkdir VelMaps')


# UNCORRECTED DATA RANGE VALUES
# Set data range to display for the transparency for the main file. Replace the parameters from the file with something a bit easier to work with
alphaminmain = displaymin
alphamaxmain = displaymax
# Set the data range to display for the colours. By default, use the user's values from the file :
colorminmain = cdisplaymin
colormaxmain = cdisplaymax
# But if the user didn't explicitly allow the colours to be different, override the user's values and use those set for transparency
if diff_colours == False:
    colorminmain = displaymin
    colormaxmain = displaymax


# Set the data ranges for the secondary file. These won't always be used but there's no harm in setting them
alphaminscnd = multivolume_datamin
alphamaxscnd = multivolume_datamax
# And the colour ranges - as above, by default these should be the user's values
colorminscnd = multivolume_colmin
colormaxscnd = multivolume_colmax
# If the user says to use different values for colour and transparency, we'll always use the colour values as already set
# However, we'll want to replace these with the transparency values if : 1) the user says NOT to use different colours and multi-component is
# not used; 2) the user says NOT to use different colours and multi-component Volume mode is used
# But, if the user says NOT to use different colours but multi-component Colour mode is used, then we override and use the colour values. This
# case is handled by default, and does not need to be set explicitly below - we only need to set the case when we set them to equal the
# transparency values
if (multivolume_diffcols == False and multi_component == False) or (multivolume_diffcols == False and multi_component == True and multivolume_type == 'Volume'):
    colorminscnd = alphaminscnd
    colormaxscnd = alphamaxscnd


# Calculate boost factors to offset both the arrays themselves and the data range for mapping. This is used when doing a logarithmic CTF with negative numbers.
boostmainalpha = 0.0
boostmaincolour = 0.0
boostsecondalpha = 0.0
boostsecondcolour = 0.0

# If logcorrect == False, then this will just return the input values unaltered
def boostfactors(minval,maxval,logcorrect):
    boost = 0.0

    # If we have a negative data range or zero we'll need to adjust with a boost
    if (minval <= 0.0 or maxval <= 0.0) and (logcorrect==True):
        boost = abs(min(minval, maxval)) + 1E-10
        # Originally had the minimum value of boost as 1.0, however, log(1+x) is not close to log(x). Hence replaced this with a very small
        # value.

    # Convert to logarithmic scale
    if logcorrect == True:
        minval = log10(minval + boost)
        maxval = log10(maxval + boost)

    return minval, maxval, boost
      

# CORRECT DATA RANGE VALUES
# 1) MAIN FILE. ALL VALUES SET HERE ARE APPLIED ONLY TO THE PRIMARY FITS FILE
# - TRANSPARENCY.
# Supply the parameter "uselogs" as this way we avoid needing an if statement
alphaminmain, alphamaxmain, boostmainalpha = boostfactors(alphaminmain, alphamaxmain, uselogs)

# - COLOURS
# If different colours enabled, do the same calculation as before but using the colour values supplied from the file.
if diff_colours == True:
    colorminmain, colormaxmain, boostmaincolour = boostfactors(colorminmain, colormaxmain, log_colours)
# Otherwise we just use the already calculated values for the transparency
if diff_colours == False:
    colorminmain, colormaxmain, boostmaincolour = alphaminmain, alphamaxmain, boostmainalpha 


# 2) SECONDARY FILE. ALL VALUES SET HERE ARE APPLIED ONLY TO THE SECONDARY FITS FILE
# - TRANSPARENCY. Won't actually be used except in true multivolume mode
alphaminscnd, alphamaxscnd, boostsecondalpha = boostfactors(alphaminscnd, alphamaxscnd, multivolume_uselogs)

# - COLOURS
# a) If different colours enabled, do the same calculation as before but using the colour values supplied from the file. Again supply the
# appropriate condition as to whether they use logs or not
# Note that when using multivolume in colour component mode, this implicitly requires the second volume to provide different colour info, so
# assume this is what the user wanted regardless of their settings
if multivolume_diffcols == True or (multi_component == True and multivolume_type == 'Colour'):
    colorminscnd, colormaxscnd, boostsecondcolour = boostfactors(colorminscnd, colormaxscnd, multivolume_logcols)
# a) If user specifies they want the same colour and transparency range, force this to be true unless in multi-component Colour mode
if (multivolume_diffcols == False and multi_component == False) or (multivolume_diffcols == False and multi_component == True and multivolume_type == 'Volume'):
#if (multivolume_diffcols == False) and (multi_component != True and multivolume_type != 'Colour'):
    colorminscnd, colormaxscnd, boostsecondcolour = alphaminscnd, alphamaxscnd, boostsecondalpha

    
# Set 2D or 3D mode
mode = viewmode

# Name of the FITS file(s)
mainfitsname = filename
mainfitsprefix = mainfitsname.split('.fits')[0]
# In case the user wants to use the same file for some reason, force the names (of the output images) to be different
secondfitsname = filename2
secondfitsprefix = secondfitsname.split('.fits')[0]+'_second'

# Set the colour scheme to use (see reference below)
#colm1 = main_colour_scheme    # Transparency colour scheme
#colm2 = 21   # Actual colour scheme
#vcolours = velocity_col # Velocity colours

# Some colour schemes are are suitable to use directly for both transparency
# and the actual colours. For the others, the transparency map needs to be set
# to greyscale.
# Okay, this is horribly inefficient method but it's the best I could come up with. The input file contains the actual name
# of the colour scheme used by matplotlib, but we can't just use the string name to choose the colours directly. So convert
# the name to a number, which is then used to do the actual selection in the script below.
def select_colour(colourstring):
    if colourstring == 'gray':
        colourvalue = 1
    if colourstring == 'hot':
        colourvalue = 2
    if colourstring == 'cold':
        colourvalue = 3
    if colourstring == 'fire':
        colourvalue = 4
    if colourstring == 'red':
        colourvalue = 5
    if colourstring == 'yellow':
        colourvalue = 6
    if colourstring == 'green':
        colourvalue = 7
    if colourstring == 'cyan':
        colourvalue = 8
    if colourstring == 'purple':
        colourvalue = 9
    if colourstring == 'highcont':
        colourvalue = 10
    if colourstring == 'jet':
        colourvalue = 11
    if colourstring == 'RdBu':
        colourvalue = 12
    if colourstring == 'cool':
        colourvalue = 13
    if colourstring == 'RdYlBu':
        colourvalue = 14
    if colourstring == 'RdYlGn':
        colourvalue = 15
    if colourstring == 'Spectral':
        colourvalue = 16
    if colourstring == 'viridis':
        colourvalue = 17
    if colourstring == 'plasma':
        colourvalue = 18
    if colourstring == 'hsv':
        colourvalue = 19
    if colourstring == 'brg':
        colourvalue = 20
    if colourstring == 'gist_rainbow':
        colourvalue = 21
    if colourstring == 'rainbow':
        colourvalue = 22
    if colourstring == 'nipy_spectral':
        colourvalue = 23
    if colourstring == 'prism':
        colourvalue = 24
    if colourstring == 'Accent':
        colourvalue = 25
    if colourstring == 'PuOr':
        colourvalue = 26
    if colourstring == 'autumn':
        colourvalue = 27  
        
    return colourvalue

# Call the subroutine to set the various different colour values
# "Colm1" sets the colour scheme to use for the transparency map. For some we can use matplotlib's ability to convert to greyscale, but for
# others this will be unsuitable. 
# In the old FRELLED, the user had to choose something sensible for the transparency. Here this will be simplified. In 3D mode, if the chosen
# colour scheme does not convert well to transparency, override the users choice and use a greyscale for alpha values. No need to do anything
# in 2D mode since transparency isn't an issue and we won't be using two different maps.


# Set defaults - we must be loading in something, so we'll be able to choose the correct values later
nx1, nx2 = 0, 0
ny1, ny2 = 0, 0
nz1, nz2 = 0, 0

# Load the primary fits file, if enabled
if DoMain == True:
    fitsfile = pyfits.open(mainfitsname)
    image = fitsfile[0].data
    header =fitsfile[0].header
    nz1 = image.shape[0]
    ny1 = image.shape[1]
    nx1 = image.shape[2]

# Load the secondary fits file if enabled - don't need its header
if multi_component == True:
    secondfitsfile = pyfits.open(filename2)
    secondimage = secondfitsfile[0].data
    nz2 = secondimage.shape[0]
    ny2 = secondimage.shape[1]
    nx2 = secondimage.shape[2]

# We could also convert the array to logs here, but in practise it's faster to do it slice by slice and this will probably use less memory

# Set the dimensions. Currently we must assume that they are identical, otherwise we can't proceed
# If we're trying to load both files, check their sizes are all identical
if (DoMain == True and DoSecond == True):
    if (nz1 != nz2) or (ny1 != ny2) or (nx1 != nx2):
        print('ERROR ! Files do not have same dimensions, cannot proceed !')
        print('Main/secondary file :')
        print('Size X =',nx1,nx2)
        print('Size Y =',ny1,ny2)
        print('Size Z =',nz1,nz2)
        quit()
        # But this should only happen if we're trying to load two files at once ! 

# If we're only trying to load one file, use the maximum of the two values 
if (DoMain == True and DoSecond == False) or (DoMain == False and DoSecond == True): 
    nz = max(nz1,nz2)
    ny = max(ny1,ny2)
    nx = max(nx1,nx2)

# Similarly, use the maximum if they're all identical
if (nz1 == nz2) and (ny1 == ny2) and (nx1 == nx2):
    nz = max(nz1,nz2)
    ny = max(ny1,ny2)
    nx = max(nx1,nx2)    

                                                  

# Disable interactive plotting in matplotlib. We actually do the plotting in PIL, not matplotlib,
# but we need matplotlib for the colour schemes. Disabling interactive plotting is just a precaution		
plt.ioff()


# For reference, the colour schemes used for the main maps (ones without a matplotlib name are custom maps)
# Tranparency = native means it's suitable for direct conversion to generate a transparency map
# Transparency = extra means we should use a separate colour scheme for the transparency
# 1 = grey                              # Matplotlib name : gray    # Transparency : native
# 2 = hot                               # Matplotlib name : hot     # Transparency : native
# 3 = cold                                                          # Transparency : native
# 4 = fire                                                          # Transparency : native
# 5 = red                                                           # Transparency : native
# 6 = yel                                                           # Transparency : native
# 7 = green                                                         # Transparency : native
# 8 = cyan                                                          # Transparency : native
# 9 = purple                                                        # Transparency : native
# 10 = high contrast                                                # Transparency : native
# 11 = rainbow                          # Matplotlib name : jet     # Transparency = extra
# 12 = red-blue                         # Matplotlib name : RdBu    # Transparency = extra
# 13 = blue-purple                      # Matplotlib name : cool    # Transparency = extra
# 14 = red-yellow-blue                  # Matplotlib name : RdYlBu  # Transparency = extra
# 15 = red-yellow-green                 # Matplotlib name : RdYlGn  # Transparency = extra
# 16 = spectrum                         # Matplotlib name : Spectral# Transparency = extra

# NEW IN FRELLED 5 !
# 17 = purple-green-yellow              # Matplotlib name : virdis  # Transparency = extra
# 18 = blue-red-yellow                  # Matplotlib name : plasma  # Transparency = extra
# 19 = cyclic rainbow                   # Matplotlib name : hsv     # Transparency = extra
# 20 = blue-red-green                   # Matplotlib name : brg     # Transparency = extra
# 21 = bright rainbow                   # Matplotlib name : gist_rainbow    # Transparency = extra
# 22 = pale rainbow                     # Matplotlib name : rainbow # Transparency = extra
# 23 = quantised rainbow                # Matplotlib name : nipy_spectral   # Transparency = native

# 24 = rapid cyclic raindbow            # Matplotlib name : prism   # Transparency = extra
# 25 = quantised colours                # Matplotlib name : Accent  # Transparency = extra
# 26 = purple-orange                    # Matplotlib name : PurOr   # Transparency = extra
# 27 = red-yellow                       # Matplotlib name : autumn  # Transparency = extra



# Define custom colourbars
# COLD
cdict = {'red': ((0.0, 0.0, 0.0),
                 (0.75, 0.0, 0.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.25, 0.0,0.0),
                 (0.75, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.25, 1.0, 1.0),
                  (1.0, 1.0, 1.0))} 

cmap1 = matplotlib.colors.LinearSegmentedColormap('cold',cdict,N=256)
plt.register_cmap(cmap=cmap1)

# FIRE
cdict2 = {'red': ((0.0, 0.0, 0.0),
                 (0.25, 1.0, 1.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                   (0.25,0.0, 0.0),
                 (0.75, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.75, 0.0, 0.0),
                  (1.0, 1.0, 1.0))} 

cmap2 = matplotlib.colors.LinearSegmentedColormap('fire',cdict2,N=256)
plt.register_cmap(cmap=cmap2)

# RED
cdict3 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 1.0, 1.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.5, 0.0, 0.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 0.0, 0.0),
                  (1.0, 1.0, 1.0))} 

cmap3 = matplotlib.colors.LinearSegmentedColormap('red',cdict3,N=256)
plt.register_cmap(cmap=cmap3)

# YELLOW
cdict4 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 1.0, 1.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.5, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 0.0, 0.0),
                  (1.0, 1.0, 1.0))} 

cmap4 = matplotlib.colors.LinearSegmentedColormap('yellow',cdict4,N=256)
plt.register_cmap(cmap=cmap4)

# GREEN
cdict5 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 0.0, 0.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                  (0.5, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 0.0, 0.0),
                  (1.0, 1.0, 1.0))} 

cmap5 = matplotlib.colors.LinearSegmentedColormap('green',cdict5,N=256)
plt.register_cmap(cmap=cmap5)

# CYAN
cdict6 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 0.0, 0.0),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.5, 1.0, 1.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 1.0, 1.0),
                  (1.0, 1.0, 1.0))} 

cmap6 = matplotlib.colors.LinearSegmentedColormap('cyan',cdict6,N=256)
plt.register_cmap(cmap=cmap6)

# PURPLE
cdict7 = {'red': ((0.0, 0.0, 0.0),
                 (0.5, 0.5, 0.5),
                 (1.0, 1.0, 1.0)),
         'green': ((0.0, 0.0, 0.0),
                 (0.5, 0.0, 0.0),
                 (1.00, 1.0, 1.0)),
         'blue': ((0.0, 0.0, 0.0),
                  (0.5, 1.0, 1.0),
                  (1.0, 1.0, 1.0))} 

cmap7 = matplotlib.colors.LinearSegmentedColormap('purple',cdict7,N=256)
plt.register_cmap(cmap=cmap7)

# HIGH CONTRAST
x = 5.0
cdict8 = {'red': ((0.0, pow(0.0,x), pow(0.0,x)),
                 (0.10, pow(0.1,x), pow(0.1,x)),
                 (0.20, pow(0.2,x), pow(0.2,x)),
                 (0.30, pow(0.3,x), pow(0.3,x)),
                 (0.40, pow(0.4,x), pow(0.4,x)),
                 (0.50, pow(0.5,x), pow(0.5,x)),
                 (0.60, pow(0.6,x), pow(0.6,x)),
                 (0.70, pow(0.7,x), pow(0.7,x)),
                 (0.80, pow(0.8,x), pow(0.8,x)),
                 (0.90, pow(0.9,x), pow(0.9,x)),
                 (1.00, pow(1.0,x), pow(1.0,x))),
        'green': ((0.0, pow(0.0,x), pow(0.0,x)),
                 (0.10, pow(0.1,x), pow(0.1,x)),
                 (0.20, pow(0.2,x), pow(0.2,x)),
                 (0.30, pow(0.3,x), pow(0.3,x)),
                 (0.40, pow(0.4,x), pow(0.4,x)),
                 (0.50, pow(0.5,x), pow(0.5,x)),
                 (0.60, pow(0.6,x), pow(0.6,x)),
                 (0.70, pow(0.7,x), pow(0.7,x)),
                 (0.80, pow(0.8,x), pow(0.8,x)),
                 (0.90, pow(0.9,x), pow(0.9,x)),
                 (1.00, pow(1.0,x), pow(1.0,x))),
         'blue': ((0.0, pow(0.0,x), pow(0.0,x)),
                 (0.10, pow(0.1,x), pow(0.1,x)),
                 (0.20, pow(0.2,x), pow(0.2,x)),
                 (0.30, pow(0.3,x), pow(0.3,x)),
                 (0.40, pow(0.4,x), pow(0.4,x)),
                 (0.50, pow(0.5,x), pow(0.5,x)),
                 (0.60, pow(0.6,x), pow(0.6,x)),
                 (0.70, pow(0.7,x), pow(0.7,x)),
                 (0.80, pow(0.8,x), pow(0.8,x)),
                 (0.90, pow(0.9,x), pow(0.9,x)),
                 (1.00, pow(1.0,x), pow(1.0,x)))}

cmap8 = matplotlib.colors.LinearSegmentedColormap('highcont',cdict8,N=256)
plt.register_cmap(cmap=cmap8)


# Default is to use full sample, loading in every single image slice. Sparse sampling tries
# to load approximately the same number of slices for each projection.
# Sparse sampling has two uses :
# 1) If the data has a strongly unequal aspect ratio, it can be helpful to sample the data
# so as to give rough equal (to the shortest axis) number of images on each projection.
# 2) For previewing large data sets, it is useful to reduce the sampling along all axes.
# For the second, set the base level of sampling to be some integer greater than 1.
xystepsize = 1
xzstepsize = 1
zystepsize = 1 

sparsesample = int(sparse_sample)

if sparsesample >=1:
    # Create array of sizes in fixed order. Then when we get the indices later on we'll
    # automatically know which axes were used.
    slicesizes = [nx,ny,nz]
    minslice = min(slicesizes)
    # Get a list of all indicies where the value is smallest (square cubes may have two
    # identical axes)
    indexPosList = [ i for i in range(len(slicesizes)) if slicesizes[i] == minslice ]
    
    # We only need to alter the step sizes if the cube size ratio is >=2. We don't care
    # which axis is smallest, we just need the ratio. So get this from the first entry
    # in the list :
    if indexPosList[0] == 0:
        smallestsize = nx
    if indexPosList[0] == 1:
        smallestsize = ny
    if indexPosList[0] == 2:
        smallestsize = nz
 
    if int(nx/smallestsize) >= 2:
        zystepsize = (int(nx/smallestsize) * zystepsize)

    if int(ny/smallestsize) >= 2:
        xzstepsize = (int(ny/smallestsize) * xzstepsize)
        
    if int(nz/smallestsize) >= 2:
        xystepsize = (int(nz/smallestsize) * xystepsize)
        
    # Multiply ALL step sizes equally by the sparse factor. This ensures even the smallest axis step is altered.
    xystepsize = xystepsize*sparsesample
    xzstepsize = xzstepsize*sparsesample
    zystepsize = zystepsize*sparsesample


# BASIC PROCEDURE
# First calibrate the image to our chosen dmin,dmax range (values equal to dmin are set to zero and
# values equal to dmax are set to 1)
#image = (image-dmin)/(dmax-dmin)
# Convert the values to colour values. A single value is enough if we just want a greyscale.
#image = numpy.uint8((image)*255)
# We could do the above steps in one line, but it doesn't actually save any time and the code looks
# less clear.

# If we want more complex colours we can use matplotlib, but this is slow. We'll have to disable the
# integer conversion above for this to work.
#image = (numpy.uint8(matplotlib.cm.hot(image)*255))

    
def export(i, slicedir, usefile):
    proj = slicedir
    # PRINT CURRENT STATUS - DISABLED. Using print statements, clearing the screen is annoying. Using stdout does not format the result correctly.
    # Also, both slow things down. For now leave this disabled, but in future, consider using the tqdm module.
    # Clear screen. 
    #clearscreen()
          
    #print('Rendering '+proj+' slice...'+str(i)+'\n')
    #sys.stdout.write('\r')
    #sys.stdout.write('Rendering '+proj+' slice...'+str(i))
    #sys.stdout.flush()

    # First set the transparency/colour ranges and the colour schemes to use for each file
    # 1) Primary FITS file. In this case, we might still also be using the secondary FITS file but only for colour.
    if usefile == 'primary':
        # Set the image name (for saving to a file), the image array to use, and the correction factors to translate the image in the event of negative logs
        imname = mainfitsprefix+'_'+str(proj)+'_'+str(mode)+'M1_'+str(i).zfill(3)
        useimage = image
        boostalpha = boostmainalpha
        boostcolour = boostmaincolour

        # Set the data ranges - have already accounted for boosting, logarithms, and set equal if different colours disabled
        usedmin = alphaminmain
        usedmax = alphamaxmain 
        # Set default colour ranges 
        usecmin = colorminmain
        usecmax = colormaxmain
        # ... unless using multi-component Colour mode (in Volume mode, the supplied file will be 'secondary')
        if multi_component == True and multivolume_type == 'Colour':
            usecmin = colorminscnd
            usecmax = colormaxscnd

        # Set the colour and transparency maps
        colm1 = select_colour(main_colour_scheme)
        # Not all colour schemes are suitable for transparency, so in 3D mode, force these to have a greyscale transparency map
        if mode == '3D':
            if colm1 >=11 and colm1 <=22:
                colm1 = 1   #select_colour('gray')
            if colm1 >=24:
                colm1 = 1   #select_colour('gray')
        # "Colm2" always generates the colours, so never any need to alter this - any colour scheme can be used for colours, just not
        # necessarily transparency. Same procedure in both 2D and 3D mode  
        colm2 = select_colour(main_colour_scheme)
        vcolours = select_colour(velocity_col)
        #... except when we're using multi-component colour mode
        if multi_component == True and multivolume_type == 'Colour' :
            colm2 = select_colour(multivolume_colours)


    # 2) Secondary FITS file. This is only the case of rendering a completely separate volume; the case of combining the two is handled in
    # the above condition
    if usefile == 'secondary':
        imname = secondfitsprefix+'_'+str(proj)+'_'+str(mode)+'M1_'+str(i).zfill(3)
        useimage = secondimage
        boostalpha = boostsecondalpha 
        boostcolour = boostsecondcolour

        # Set the data and colour ranges. As for the main file, have already accounted for boosting, logarithms, and set equal if different
        # colours disabled
        usedmin = alphaminscnd
        usedmax = alphamaxscnd
        usecmin = colorminscnd
        usecmax = colormaxscnd

        # Set the colour and transparency maps
        colm1 = select_colour(multivolume_colours)
        if mode == '3D':
            # Not all colour schemes are suitable for transparency, so give these ones a greyscale transparency map
            if colm1 >=11 and colm1 <=22:
                colm1 = 1   #select_colour('gray')
            if colm1 >=24:
                colm1 = 1   #select_colour('gray')
            # "Colm2" always generates the colours, so never any need to alter this - any colour scheme can be used for colours, just not necessarily transparency   
            colm2 = select_colour(multivolume_colours)

    
    # First, extract the current slice and scale it appropriately. Extract two copies of this, one for the alpha and one for colour
    # (sometimes these will be identical but sometimes different)
    # useimage = the main image to use
    # secondimage = only for the case of multi-volume Colour mode. This comes from the secondary FITS file.
    # In multi-component Volume mode, we still only work with one FITS file at a time - useimage will be the primary or the secondary, set
    # above, depending on which was supplied to this routine
    # In multi-componennt Colour mode we have to explicitly use the secondary FITS file for the colour map
    if proj == 'XY':
        mainalphaslice = useimage[i,:,:] + boostalpha
        if multi_component == False or (multi_component == True and multivolume_type == 'Volume'):
            maincolorslice = useimage[i,:,:] + boostcolour
        if multi_component == True and multivolume_type == 'Colour' :
            maincolorslice = secondimage[i,:,:] + boostsecondcolour
            
    if proj == 'XZ':
        mainalphaslice = useimage[:,i,:] + boostalpha
        if multi_component == False or (multi_component == True and multivolume_type == 'Volume'):
            maincolorslice = useimage[:,i,:] + boostcolour
        if multi_component == True and multivolume_type == 'Colour' :
            maincolorslice = secondimage[:,i,:] + boostsecondcolour
            
    if proj == 'ZY':
        mainalphaslice = useimage[:,:,i] + boostalpha
        if multi_component == False or (multi_component == True and multivolume_type == 'Volume'):
            maincolorslice = useimage[:,:,i] + boostcolour
        if multi_component == True and multivolume_type == 'Colour' :
            maincolorslice = secondimage[:,:,i] + boostsecondcolour

##    # Save extracted maps as files, for testing purposes
##    if i == 40:
##       transfile = open('TransparencyExperimental.txt','w')
##       colfile   = open('ColoursExperimental.txt','w')
##       for x in range(mainalphaslice.shape[1]):
##          for y in range(mainalphaslice.shape[0]):
##                transfile.write(str(x)+' '+str(y)+' '+str(mainalphaslice[y,x])+'\n')
##                colfile.write(str(x)+' '+str(y)+' '+str(maincolorslice[y,x])+'\n')
##
##       transfile.close()
##       colfile.close()


    # Convert different maps to logs if necessary.
    # 1) ALPHA MAP. Very simple, only depends on whether we're using the primary or secondary file and whether the corresponding toggles are enabled or not.
	# If not used, do nothing - already have the existing linear map !
    # Primary FITS file with logs enabled :
    if usefile == 'primary' and uselogs == True:
        mainalphaslice = numpy.log10(mainalphaslice)
    # Secondary FITS file used in true multi-volume mode with use secondary logs enabled :
    if usefile == 'secondary' and multi_component == True and multivolume_type == 'Volume' and multivolume_uselogs == True:
        mainalphaslice = numpy.log10(mainalphaslice)
    # All other configurations of the secondary file would have it only used for colours (handled below), or with logs disabled

    # 2) COLOUR MAP
    # This is a more complicated than the transparency case, not least because we might be using multi-component Colour mode. Instead of having complicated "if"
	# conditions, have all cases set a check whether to apply logs to the colour map or not. Make the logarithmic map itseld (if necessary) only at the end. 
	# The different settings as to whether to use logs for the colour maps or not originate from different parts of the GUI depending on the mode.
	# Single-volume mode : Main and Advanced panels
	# Mutli-volume Colour mode : Main and Multi-volume panels
	# Multi-volume Volume mode : Main and Advanced panels for primary file, Multi-volume panel for secondary file
	# These settings might be a bit redundant, duplicating some code, but it's probably clearer this way !
    colourlogs = False
    
    # First, case of using the primary file. This could be either using standard mode, where both alpha and transparency maps are generated from the same file, or
    # multi-volume colour mode, in which case the primary file sets the transparency map and the secondary file sets the colours.
    # The case of true multi-volume mode is evaluated below.
    if usefile == 'primary':
        # A) Standard single-volume mode :
        if multi_component == False:
            # Main use logs enabled, different colours disabled (log colours thus irrelevant)
            if uselogs == True and diff_colours == False:
                colourlogs = True
            # Main use logs disabled, different colours enabled, log colours enabled    
            if uselogs == False and diff_colours == True and log_colours == True:
                colourlogs = True
            # Everything enabled
            if uselogs == True and diff_colours == True and log_colours == True:
                colourlogs = True
                
        # B) Multi-volume colour mode. Here we use the multivolume panel settings for the CTF. 
        if multi_component == True and multivolume_type == 'Colour' :
            # Secondary use logs enabled, secondary different colours disabled (secondary log colours thus irrelevant)
            if multivolume_uselogs == True and multivolume_diffcols == False:
                colourlogs = True
            # Secondary use logs disabled, different colours enabled, log colours enabled    
            if multivolume_uselogs == False and multivolume_diffcols == True and multivolume_logcols == True:
                colourlogs = True
            # Everything enabled
            if multivolume_uselogs == True and multivolume_diffcols == True and multivolume_logcols == True:
                colourlogs = True            
                
        # C) Multi-volume Volume mode. Here we use the advanced panel settings for the primary file.
        if multi_component == True and multivolume_type == 'Volume' :    
            # Main use logs enabled, different colours disabled (log colours thus irrelevant)
            if uselogs == True and diff_colours == False:
                colourlogs = True
            # Main use logs disabled, different colours enabled, log colours enabled    
            if uselogs == False and diff_colours == True and log_colours == True:
                colourlogs = True
            # Everything enabled
            if uselogs == True and diff_colours == True and log_colours == True:
                colourlogs = True            
                
    # Second, using the secondary file. This ONLY happens in mult-volume Volume mode, but set the condition just to be clear.
    if usefile == 'secondary':
        if multi_component == True and multivolume_type == 'Volume' :
            # Secondary use logs enabled, secondary different colours disabled (secondary log colours thus irrelevant)
            if multivolume_uselogs == True and multivolume_diffcols == False:
                colourlogs = True
            # Secondary use logs disabled, different colours enabled, log colours enabled    
            if multivolume_uselogs == False and multivolume_diffcols == True and multivolume_logcols == True:
                colourlogs = True
            # Everything enabled
            if multivolume_uselogs == True and multivolume_diffcols == True and multivolume_logcols == True:
                colourlogs = True            
                
              
    # By now we should have covered every possible eventuality so we can go ahead and convert to logs, if specified
    if colourlogs == True:
        maincolorslice = numpy.log10(maincolorslice)

    
    # Scale the image arrays to the data ranges provided
    # Alpha array always uses its own values
    mainalphaslice = (mainalphaslice - usedmin)/(usedmax-usedmin)
    mainalphaslice[mainalphaslice < 0.0] = 0.0
    mainalphaslice[mainalphaslice > 1.0] = 1.0
    # Colour array uses separate values, but these may be the same (set earlier in the code, if necessary)
    maincolorslice = (maincolorslice - usecmin)/(usecmax-usecmin)
    maincolorslice[maincolorslice < 0.0] = 0.0
    maincolorslice[maincolorslice > 1.0] = 1.0


    # Have to rename due to use of previous syntax in remaining code
    aimslice = mainalphaslice
    cimslice = maincolorslice

                    
    if DoExport == True:   
      # Generate the transparency component. If we want it to be greyscale, then we can convert 
      # it directly from the numpy array into an RGB format (fast)
      # Weird syntax difference to note : when converting an array directly to the image format,
      # have to multiply by 255 INSIDE brackets. But when using the matplotlib conversion, have to
      # do this OUTSIDE brackets. Presumably matplotlib already does a rescaling ?
      # Might want to add a special case for using the same image if d1,d2 are near identical
      # (use math.isclose function)
      # Only generate the transparency map in 3D mode
      # Surely we can simplify this... generate colour and transparency maps in a single step ! In
      # 3D mode, for colour schemes not black at the lowest end, use greyscale for transparency
        if mode == '3D':
            if colm1 == 1:
                transpmap = Image.fromarray(numpy.uint8(aimslice*255))
                     
            # If we want some other colour scheme then we have to use the matplotlib colour conversion
            # function (slow). Remember, most of the time the first colour map is not the user's choice
            # but is forced to be 1 (grey) to generate a correct transparency map. Here the other
            # possibilities are preserved, just in case, but almost always unused.   
            if colm1 != 1:
                # Standard matplotlib colour schemes :
                if colm1 == 2:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.hot(aimslice)*255))
                if colm1 == 11:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.jet(aimslice)*255))
                if colm1 == 12:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdBu(aimslice)*255))
                if colm1 == 13:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.cool(aimslice)*255))
                if colm1 == 14:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlBu(aimslice)*255))
                if colm1 == 15:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlGn(aimslice)*255))
                if colm1 == 16:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.Spectral(aimslice)*255))
                if colm1 == 17:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.viridis(aimslice)*255))
                if colm1 == 18:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.plasma(aimslice)*255))
                if colm1 == 19:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.hsv(aimslice)*255))
                if colm1 == 20:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.brg(aimslice)*255))
                if colm1 == 21:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.gist_rainbow(aimslice)*255))
                if colm1 == 22:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.rainbow(aimslice)*255))
                if colm1 == 23:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.nipy_spectral(aimslice)*255))      
                if colm1 == 24:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.prism(aimslice)*255))  
                if colm1 == 25:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.Accent(aimslice)*255))
                if colm1 == 26:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.PuOr(aimslice)*255))
                if colm1 == 27:
                    transpmap = Image.fromarray(numpy.uint8(matplotlib.cm.autumn(aimslice)*255))
                
                # Custom colourmaps    
                if colm1 == 3:
                    custmap = plt.get_cmap('cold')
                    transpmap = Image.fromarray(numpy.uint8(custmap(aimslice)*255))
                if colm1 == 4:
                    custmap = plt.get_cmap('fire')
                    transpmap = Image.fromarray(numpy.uint8(custmap(aimslice)*255))
                if colm1 == 5:
                    custmap = plt.get_cmap('red')
                    transpmap = Image.fromarray(numpy.uint8(custmap(aimslice)*255))
                if colm1 == 6:
                    custmap = plt.get_cmap('yellow')
                    transpmap = Image.fromarray(numpy.uint8(custmap(aimslice)*255))
                if colm1 == 7:
                    custmap = plt.get_cmap('green')
                    transpmap = Image.fromarray(numpy.uint8(custmap(aimslice)*255))
                if colm1 == 8:
                    custmap = plt.get_cmap('cyan')
                    transpmap = Image.fromarray(numpy.uint8(custmap(aimslice)*255))
                if colm1 == 9:
                    custmap = plt.get_cmap('purple')
                    transpmap = Image.fromarray(numpy.uint8(custmap(aimslice)*255))
                if colm1 == 10:
                    custmap = plt.get_cmap('highcont')
                    transpmap = Image.fromarray(numpy.uint8(custmap(aimslice)*255))     
                
                # Need to convert to greyscale for an alpha map. This may not work well for all colour
                # schemes !
                transpmap = transpmap.convert('L')
                       
                        
        # Next generate the colour component, in the same way. This is done in the same way for 3D and 2D mode.
        if colm2 == 1:
            colmap = Image.fromarray(numpy.uint8(cimslice*255))
            
        if colm2 != 1:
            # Standard matplotlib colour schemes
            if colm2 == 2:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.hot(cimslice)*255))
            if colm2 == 11:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.jet(cimslice)*255))
            if colm2 == 12:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdBu(cimslice)*255))
            if colm2 == 13:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.cool(cimslice)*255))
            if colm2 == 14:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlBu(cimslice)*255))
            if colm2 == 15:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlGn(cimslice)*255))
            if colm2 == 16:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.Spectral(cimslice)*255))
            if colm2 == 17:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.viridis(cimslice)*255))
            if colm2 == 18:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.plasma(cimslice)*255))
            if colm2 == 19:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.hsv(cimslice)*255))
            if colm2 == 20:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.brg(cimslice)*255))
            if colm2 == 21:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.gist_rainbow(cimslice)*255))
            if colm2 == 22:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.rainbow(cimslice)*255))
            if colm2 == 23:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.nipy_spectral(cimslice)*255))
            if colm2 == 24:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.prism(cimslice)*255))
            if colm2 == 25:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.Accent(cimslice)*255))
            if colm2 == 26:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.PuOr(cimslice)*255))
            if colm2 == 27:
                colmap = Image.fromarray(numpy.uint8(matplotlib.cm.autumn(cimslice)*255))
                    
            # Custom colourmaps
            if colm2 == 3:
                custmap = plt.get_cmap('cold')
                colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))
            if colm2 == 4:
                custmap = plt.get_cmap('fire')
                colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))
            if colm2 == 5:
                custmap = plt.get_cmap('red')
                colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))
            if colm2 == 6:
                custmap = plt.get_cmap('yellow')
                colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))
            if colm2 == 7:
                custmap = plt.get_cmap('green')
                colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))
            if colm2 == 8:
                custmap = plt.get_cmap('cyan')
                colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))
            if colm2 == 9:
                custmap = plt.get_cmap('purple')
                colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))
            if colm2 == 10:
                custmap = plt.get_cmap('highcont')
                colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))
                
        # In 3D mode, combine with the transparency map. In 2D mode we already have colmap and that's all we need        
        if mode == '3D':
            colmap.putalpha(transpmap)
        
        # HERE FLIP IMAGE VERTCALLY
        #Image.FLIP_LEFT_RIGHT
        # Not necessary - can do in Blender's image texture (fast)
        
        colmap.save(maindir+'/'+proj+'/'+imname+'.png')
        

# Produce the velocity maps for each channel
def plotvels(i):
    # Select the velocity colour map
    vcolours = select_colour(velocity_col)

    # Calculate the current channel as a fraction of the range - used to calculate the colour
    chanfrac = float(i)/float(nz)
    # Create a 2x2 pixel array for the image
    vimage = numpy.asarray([[chanfrac,chanfrac],[chanfrac,chanfrac]])

    if vcolours == 1:
        velmap = Image.fromarray(numpy.uint8(vimage*255))
        
    if vcolours != 1:
        # Standard matplotlib colour schemes
        if vcolours == 2:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.hot(vimage)*255))
        if vcolours == 11:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.jet(vimage)*255))
        if vcolours == 12:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdBu(vimage)*255))
        if vcolours == 13:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.cool(vimage)*255))
        if vcolours == 14:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlBu(vimage)*255))
        if vcolours == 15:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlGn(vimage)*255))
        if vcolours == 16:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.Spectral(vimage)*255))
        if vcolours == 17:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.viridis(vimage)*255))
        if vcolours == 18:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.plasma(vimage)*255))
        if vcolours == 19:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.hsv(vimage)*255))
        if vcolours == 20:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.brg(vimage)*255))
        if vcolours == 21:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.gist_rainbow(vimage)*255))
        if vcolours == 22:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.rainbow(vimage)*255))
        if vcolours == 23:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.nipy_spectral(vimage)*255))
        if vcolours == 24:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.prims(vimage)*255))  
        if vcolours == 25:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.Accent(vimage)*255))
        if vcolours == 26:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.PuOr(vimage)*255))
        if vcolours == 27:
            velmap = Image.fromarray(numpy.uint8(matplotlib.cm.autumn(vimage)*255))
                 
        # Custom colourmaps
        if vcolours == 3:
            custmap = plt.get_cmap('cold')
            velmap = Image.fromarray(numpy.uint8(custmap(vimage)*255))
        if vcolours == 4:
            custmap = plt.get_cmap('fire')
            velmap = Image.fromarray(numpy.uint8(custmap(vimage)*255))
        if vcolours == 5:
            custmap = plt.get_cmap('red')
            velmap = Image.fromarray(numpy.uint8(custmap(vimage)*255))
        if vcolours == 6:
            custmap = plt.get_cmap('yellow')
            velmap = Image.fromarray(numpy.uint8(custmap(vimage)*255))
        if vcolours == 7:
            custmap = plt.get_cmap('green')
            velmap = Image.fromarray(numpy.uint8(custmap(vimage)*255))
        if vcolours == 8:
            custmap = plt.get_cmap('cyan')
            velmap = Image.fromarray(numpy.uint8(custmap(vimage)*255))
        if vcolours == 9:
            custmap = plt.get_cmap('purple')
            velmap = Image.fromarray(numpy.uint8(custmap(vimage)*255))
        if vcolours == 10:
            custmap = plt.get_cmap('highcont')
            velmap = Image.fromarray(numpy.uint8(custmap(vimage)*255))
    
    imname = mainfitsprefix+'_Channel_'+str(i).zfill(3)
    
    # Save the image file
    velmap.save(maindir+'/VelMaps/'+imname+'.png')
 
        
if __name__ == '__main__':		
  
    # Convert the FITS file itself
    if DoMain == True:
        # Iterate over every projection requested
        # TRY REMOVING CHUNKSIZE
        for proj in projlist:
            print('Primary FITS file - doing projection ',proj)
            if proj == 'XY':
                slicens = [i for i in range(0,nz,xystepsize)] 
                parmap.map(export, slicens, proj, 'primary')
            if proj == 'XZ':
                slicens = [i for i in range(0,ny,xzstepsize)] 
                parmap.map(export, slicens, proj, 'primary')
            if proj == 'ZY':
                slicens = [i for i in range(0,nx,zystepsize)]  
                parmap.map(export, slicens, proj, 'primary')
        print('Done !')


    # Read in from the file whether we should produce the second file as well/instead
    if DoSecond == True:
        for proj in projlist:
            print('Secondary FITS file - doing projection ',proj)
            if proj == 'XY':
                slicens = [i for i in range(0,nz,xystepsize)] 
                parmap.map(export, slicens, proj, 'secondary')
            if proj == 'XZ':
                slicens = [i for i in range(0,ny,xzstepsize)] 
                parmap.map(export, slicens, proj,  'secondary')
            if proj == 'ZY':
                slicens = [i for i in range(0,nx,zystepsize)]  
                parmap.map(export, slicens, proj,  'secondary')
        print('Done !')            
        
    # Produce the velocity maps for each channel
    if DoVels == True:
        print('Generating velocity maps...')
        slicens = [i for i in range(nz)]
        parmap.map(plotvels, slicens)
        
        # We also need to produce one single map each for the XZ and ZY projections
        vxz = numpy.zeros((nz,nx))
        for i in range(nz):
            vxz[i,:] = float(i)/float(nz)

        vcolours = select_colour(velocity_col)
                
        if vcolours == 1:
            velmap = Image.fromarray(numpy.uint8(vxz*255))
            
        if vcolours != 1:
            # Standard matplotlib colour schemes
            print('Getting vmap from elsewhere...')
            if vcolours == 2:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.hot(vxz)*255))
            if vcolours == 11:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.jet(vxz)*255))
            if vcolours == 12:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdBu(vxz)*255))
            if vcolours == 13:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.cool(vxz)*255))
            if vcolours == 14:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlBu(vxz)*255))
            if vcolours == 15:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlGn(vxz)*255))
            if vcolours == 16:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.Spectral(vxz)*255))
            if vcolours == 17:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.viridis(vxz)*255))
            if vcolours == 18:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.plasma(vxz)*255))
            if vcolours == 19:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.hsv(vxz)*255))
            if vcolours == 20:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.brg(vxz)*255))
            if vcolours == 21:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.gist_rainbow(vxz)*255))
            if vcolours == 22:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.rainbow(vxz)*255))
            if vcolours == 23:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.nipy_spectral(vxz)*255))
            if vcolours == 24:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.prims(vxz)*255))  
            if vcolours == 25:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.Accent(vxz)*255))
            if vcolours == 26:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.PuOr(vxz)*255))
            if vcolours == 27:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.autumn(vxz)*255))
                     
            # Custom colourmaps
            if vcolours == 3:
                custmap = plt.get_cmap('cold')
                velmap = Image.fromarray(numpy.uint8(custmap(vxz)*255))
            if vcolours == 4:
                custmap = plt.get_cmap('fire')
                velmap = Image.fromarray(numpy.uint8(custmap(vxz)*255))
            if vcolours == 5:
                custmap = plt.get_cmap('red')
                velmap = Image.fromarray(numpy.uint8(custmap(vxz)*255))
            if vcolours == 6:
                custmap = plt.get_cmap('yellow')
                velmap = Image.fromarray(numpy.uint8(custmap(vxz)*255))
            if vcolours == 7:
                custmap = plt.get_cmap('green')
                velmap = Image.fromarray(numpy.uint8(custmap(vxz)*255))
            if vcolours == 8:
                custmap = plt.get_cmap('cyan')
                velmap = Image.fromarray(numpy.uint8(custmap(vxz)*255))
            if vcolours == 9:
                custmap = plt.get_cmap('purple')
                velmap = Image.fromarray(numpy.uint8(custmap(vxz)*255))
            if vcolours == 10:
                custmap = plt.get_cmap('highcont')
                velmap = Image.fromarray(numpy.uint8(custmap(vxz)*255))       
                         
        velmap.save(maindir+'/VelMaps/'+mainfitsprefix+'_XZvcmap.png')

            
        vzy = numpy.zeros((ny,nz))
        for i in range(nz):
            vzy[:,i] = float(i)/float(nz)

        if vcolours == 1:
            velmap = Image.fromarray(numpy.uint8(vzy*255))
            
        if vcolours != 1:
            # Standard matplotlib colour schemes
            if vcolours == 2:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.hot(vzy)*255))
            if vcolours == 11:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.jet(vzy)*255))
            if vcolours == 12:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdBu(vzy)*255))
            if vcolours == 13:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.cool(vzy)*255))
            if vcolours == 14:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlBu(vzy)*255))
            if vcolours == 15:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlGn(vzy)*255))
            if vcolours == 16:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.Spectral(vzy)*255))
            if vcolours == 17:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.viridis(vzy)*255))
            if vcolours == 18:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.plasma(vzy)*255))
            if vcolours == 19:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.hsv(vzy)*255))
            if vcolours == 20:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.brg(vzy)*255))
            if vcolours == 21:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.gist_rainbow(vzy)*255))
            if vcolours == 22:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.rainbow(vzy)*255))
            if vcolours == 23:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.nipy_spectral(vzy)*255))
            if vcolours == 24:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.prims(vzy)*255))  
            if vcolours == 25:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.Accent(vzy)*255))
            if vcolours == 26:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.PuOr(vzy)*255))
            if vcolours == 27:
                velmap = Image.fromarray(numpy.uint8(matplotlib.cm.autumn(vzy)*255))
                     
            # Custom colourmaps
            if vcolours == 3:
                custmap = plt.get_cmap('cold')
                velmap = Image.fromarray(numpy.uint8(custmap(vzy)*255))
            if vcolours == 4:
                custmap = plt.get_cmap('fire')
                velmap = Image.fromarray(numpy.uint8(custmap(vzy)*255))
            if vcolours == 5:
                custmap = plt.get_cmap('red')
                velmap = Image.fromarray(numpy.uint8(custmap(vzy)*255))
            if vcolours == 6:
                custmap = plt.get_cmap('yellow')
                velmap = Image.fromarray(numpy.uint8(custmap(vzy)*255))
            if vcolours == 7:
                custmap = plt.get_cmap('green')
                velmap = Image.fromarray(numpy.uint8(custmap(vzy)*255))
            if vcolours == 8:
                custmap = plt.get_cmap('cyan')
                velmap = Image.fromarray(numpy.uint8(custmap(vzy)*255))
            if vcolours == 9:
                custmap = plt.get_cmap('purple')
                velmap = Image.fromarray(numpy.uint8(custmap(vzy)*255))
            if vcolours == 10:
                custmap = plt.get_cmap('highcont')
                velmap = Image.fromarray(numpy.uint8(custmap(vzy)*255))       
        
        velmap.save(maindir+'/VelMaps/'+mainfitsprefix+'_ZYvcmap.png')
        
        print('Done !')

    # Close both FITS files
    try:
        fitsfile.close()
    except:
        pass
    try:
        secondfitsfile.close()
    except:
        pass
