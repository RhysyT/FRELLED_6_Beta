# Get the stretch factor of the data currently displayed. User can request either just the stretch factor or also the data 
# dimensions (in pixels)

# Script imported as function(s) in AddRegionButton.py; AnimateHeightfield.py; CentreCursorButton.py; ExportRegionButton.py;
# FRELLEDAnalysis.py; FRELLEDGUI.py; GenerateRegionMapButton.py; HeightfieldTest.py; MakeFITSButton.py; MakeMap_FluxContours.py
# MakeMap_PeakFluxContours.py; MakeMap_Renzo.py; MakeMap_SumFlux.py; MakeMap_SumFlux4.py; MakeMap_SumFlux5.py; 
# MakeMap_SumFluxExp1.py; MakeMap_SumFluxExp2.py; MaskFITSButton.py; MiriadQuickButton.py; PeakCursorButton.py; SafetyCheck.py;
# ViewXYButton.py; ViewXZButton.py; ViewZYButton.py; WhereAmI.py

import bpy
import imp

# Script imported as a function
import GetHeaderFileName
imp.reload(GetHeaderFileName)
from GetHeaderFileName import getheadername

def getstretch(request):
    # We could open the FITS file itself but we already have the header, and that's faster to access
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
        
    # Only need to alter the stretch factor if stretching was actually enabled
    stretchfac = 1.0
    cubestretch = bpy.data.scenes['Blender Data'].custom_props.do_stretch
    if cubestretch == True:
        stretchfac = sizex/sizez
        
    # BUT... what if we're using an old file, and we haven't reloaded the DisplayFile, so the setting is wrong ? We can still 
    # check by using the "outline" object ! This will override the user's choice in the GUI, as it's more important what was 
    # already actually loaded than what the user wants
    dmode = bpy.data.scenes['Blender Data'].custom_props.viewmode
    OutlineName = dmode+'WholeCubeAxes_Outline'
    OutlineOb = bpy.data.objects.get(OutlineName)
    if OutlineOb is not None:
        loadedsizex = OutlineOb.dimensions[0]
        loadedsizez = OutlineOb.dimensions[1]
        
        # If the outline size equals the cube dimensions, then no stretching was used
        if loadedsizez == sizez:
            stretchfac = 1.0
        # Otherwise, it's been stretched
        if loadedsizez != sizez:
            stretchfac = loadedsizez/sizez
    
    # Can return either just the stretch factor or also the cube size
    if request == 'onlystretch':
        return stretchfac
    if request == 'allcubesize':
        return sizex, sizey, sizez, stretchfac