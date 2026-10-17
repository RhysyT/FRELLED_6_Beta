# Gets the filename of the FITS header text file.

# Script imported as function(s) in CentreCursorButton.py; CheckBlanks.py; CheckFITSHeader.py; CreateBlanks.py; 
# EnableHeights.py; FRELLEDAnalysis.py; FRELLEDFigures.py; FRELLEDGUI.py; GenerateIsos.py; GetStretch.py; GetWCSCoordType.py;
# LoadDataButton.py; LoadImages.py; LoadImages2D.py; MakeMap_Flux.py; MakeMap_FluxContours.py; MakeMap_SDSS.py; 
# MakeMap_SumFlux.py; MakeMap_SumFlux4.py; MakeMap_SumFlux5.py; MakeMap_SumFluxExp1.py; MakeMap_SumFluxExp2.py; 
# MiriadFullButton.py; MiriadQuickButton.py; PeakCursorButton.py; RealAxes.py; SetShort.py; SumCorrect.py

import bpy
import re

def getheadername():
	
    CP = bpy.data.scenes['Blender Data'].custom_props
	
    fitsbasename = re.split('.fit', CP.fits_file, flags=re.IGNORECASE)[0]
    fitsheaderfilename = CP.fits_file.split('.')[0]+'FitsHeader.txt'

    return(fitsheaderfilename)