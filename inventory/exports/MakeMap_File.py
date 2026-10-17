# Module containing three connected functions : 
# 1) makecustomcolours - generates user-defined colour transfer functions in matplotlib format; not used directly
# 2) makecolourimage - takes a supplied 2D array (data range 0..1) and converts it to a matplotlib format colour array
# 3) getcolour - takes a supplied value in range 0..1 and converts this to the RGB value for the specified colour transfer 
# function

# Script imported as function(s) in GenerateIsos.py; MakeMap_Flux.py; MakeMap_FluxContours.py; MakeMap_PeakFlux.py;
# MakeMap_PeakFluxContours.py; MakeMap_Renzo.py; MakeMap_SumFlux.py; MakeMap_SumFlux4.py; MakeMap_SumFluxExp1.py;
# MakeMap_Velocity.py

import bpy
import numpy
import PIL
from PIL import Image
import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props


# Define custom colourbars
def makecustomcolours():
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
    
    # SOLID
    # Get the desired RGB values
    solidred = AP.region_colour[0]
    solidgrn = AP.region_colour[1]
    solidblu = AP.region_colour[2]
    
    cdict9 = {'red': ((0.0, solidred, solidred),
                     (1.0, solidred, solidred)),
             'green': ((0.0, solidgrn, solidgrn),
                     (1.0, solidgrn, solidgrn)),
             'blue': ((0.0, solidblu, solidblu),
                      (1.0, solidblu, solidblu))} 

    cmap9 = matplotlib.colors.LinearSegmentedColormap('solid',cdict9,N=256)
    plt.register_cmap(cmap=cmap9)     


makecustomcolours()


# Convert the supplied scaled array to an image
def makecolourimage(cimslice):
    if AP.map_colours == 'gray':
        colmap = Image.fromarray(numpy.uint8(cimslice*255))                    
    if AP.map_colours == 'hot':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.hot(cimslice)*255))                    
    if AP.map_colours == 'cold':
        custmap = plt.get_cmap('cold')
        colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))                    
    if AP.map_colours == 'fire':
        custmap = plt.get_cmap('fire')
        colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))                    
    if AP.map_colours == 'red':
        custmap = plt.get_cmap('red')
        colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))                    
    if AP.map_colours == 'yellow':
        custmap = plt.get_cmap('yellow')
        colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))                   
    if AP.map_colours == 'green':
        custmap = plt.get_cmap('green')
        colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))
    if AP.map_colours == 'cyan':
        custmap = plt.get_cmap('cyan')
        colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))                   
    if AP.map_colours == 'purple':
        custmap = plt.get_cmap('purple')
        colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))                    
    if AP.map_colours == 'highcont':
        custmap = plt.get_cmap('highcont')
        colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))   
    if AP.map_colours == 'solid':
        custmap = plt.get_cmap('solid')
        colmap = Image.fromarray(numpy.uint8(custmap(cimslice)*255))                      
    if AP.map_colours == 'jet':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.jet(cimslice)*255))                    
    if AP.map_colours == 'RdBu':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdBu(cimslice)*255))                    
    if AP.map_colours == 'cool':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.cool(cimslice)*255))                    
    if AP.map_colours == 'RdYlBu':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlBu(cimslice)*255))                    
    if AP.map_colours == 'RdYlGn':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.RdYlGn(cimslice)*255))                    
    if AP.map_colours == 'Spectral':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.Spectral(cimslice)*255))                    
    if AP.map_colours == 'viridis':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.viridis(cimslice)*255))                    
    if AP.map_colours == 'plasma':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.plasma(cimslice)*255))                    
    if AP.map_colours == 'hsv':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.hsv(cimslice)*255))                    
    if AP.map_colours == 'brg':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.brg(cimslice)*255))                   
    if AP.map_colours == 'gist_rainbow':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.gist_rainbow(cimslice)*255))                    
    if AP.map_colours == 'rainbow':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.rainbow(cimslice)*255))                    
    if AP.map_colours == 'nipy_spectral':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.nipy_spectral(cimslice)*255))                   
    if AP.map_colours == 'prism':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.prism(cimslice)*255))                   
    if AP.map_colours == 'Accent':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.Accent(cimslice)*255))                    
    if AP.map_colours == 'PuOr':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.PuOr(cimslice)*255))                   
    if AP.map_colours == 'autumn':
        colmap = Image.fromarray(numpy.uint8(matplotlib.cm.autumn(cimslice)*255))
        
    return colmap


# Returns the RGB value of a specified fraction (0.0-1.0) for the currently selected colour scheme
def getcolour(fraction):
    AP = bpy.data.scenes['Blender Data'].analysis_props
    # Get the Colour Transfer Function
    # Set to be "none" by default as there's a special case when the user requests a solid colour
    CTF = None
    
    # Standard colours
    if AP.map_colours == 'gray':
        CTF = plt.get_cmap('gray')
    
    if AP.map_colours == 'jet':
        CTF = plt.get_cmap('jet')
                                             
    if AP.map_colours == 'RdBu':
        CTF = plt.get_cmap('RdBu')
                                              
    if AP.map_colours == 'cool':
        CTF = plt.get_cmap('cool')
                                               
    if AP.map_colours == 'RdYlBu':
        CTF = plt.get_cmap('RdYlBu')
                                                
    if AP.map_colours == 'RdYlGn':
        CTF = plt.get_cmap('RdYlGn')
                                                
    if AP.map_colours == 'Spectral':
        CTF = plt.get_cmap('Spectral')
                                              
    if AP.map_colours == 'viridis':
        CTF = plt.get_cmap('viridis')
                                                
    if AP.map_colours == 'plasma':
        CTF = plt.get_cmap('plasma')
                                                
    if AP.map_colours == 'hsv':
        CTF = plt.get_cmap('hsv')
                                                
    if AP.map_colours == 'brg':
        CTF = plt.get_cmap('brg')
                                           
    if AP.map_colours == 'gist_rainbow':
        CTF = plt.get_cmap('gist_rainbow')
                                                
    if AP.map_colours == 'rainbow':
        CTF = plt.get_cmap('rainbow')
                                                
    if AP.map_colours == 'nipy_spectral':
        CTF = plt.get_cmap('nipy_spectral')
                                              
    if AP.map_colours == 'prism':
        CTF = plt.get_cmap('prism')
                                               
    if AP.map_colours == 'Accent':
        CTF = plt.get_cmap('Accent')
                                                
    if AP.map_colours == 'PuOr':
        CTF = plt.get_cmap('PuOr')
                                               
    if AP.map_colours == 'autumn':
         CTF = plt.get_cmap('PuOr')
         
    # Custom colours. makecustomcolours function has already been called
    if AP.map_colours == 'cold':
        CTF = plt.get_cmap('cold') 
        
    if AP.map_colours == 'fire':
        CTF = plt.get_cmap('fire')
     
    if AP.map_colours == 'red':
        CTF = plt.get_cmap('red')
                
    if AP.map_colours == 'yellow':
        CTF = plt.get_cmap('yellow')
                
    if AP.map_colours == 'green':
        CTF = plt.get_cmap('green')
                
    if AP.map_colours == 'cyan':
        CTF = plt.get_cmap('cyan')
                
    if AP.map_colours == 'purple':
        CTF = plt.get_cmap('purple')
       
    if AP.map_colours == 'highcont':
        CTF = plt.get_cmap('highcont')       
    
    # Special case that the user has requested a "solid" colour - this will give every contour the value specified in the 
    # colour picker box     
    if AP.map_colours == 'solid':
        RGB = AP.contour_colour
    
    # Otherwise use the CTF
    if CTF is not None:   
        # Get RGBA values from the colour map
        RGBA = CTF(fraction)
        # Convert to RGB so we can set the material colour
        RGB = (RGBA[0], RGBA[1], RGBA[2])
    
    return RGB
