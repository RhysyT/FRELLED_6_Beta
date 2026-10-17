# Function to return essential object coordinates as nice simple variables

# Script imported as function(s) in CreateMapOb.py; FRELLEDAnalysis.py; FindObjectDistance.py; MakeFITSButton.py; 
# MakeMap_FluxContours.py; MakeMap_PeakFluxContours.py; MakeMap_Renzo.py; MakeMap_SumFlux.py; MakeMap_SumFlux4.py; 
# MakeMap_SumFluxExp1.py; MakeMap_SumFluxExp2.py; MaskFITSButton.py; MiriadQuickButton.py; SafetyCheck.py; ViewXYButton.py; 
# ViewXZButton.py; ViewZYButton.py

import bpy

def getregcoordsize(thisob):
    ox = thisob.location[0]
    oy = thisob.location[1]
    oz = thisob.location[2]
                        
    osx = thisob.scale[0]
    osy = thisob.scale[1]
    osz = thisob.scale[2]
        
    wx = thisob.dimensions[0]
    wy = thisob.dimensions[1]
    wz = thisob.dimensions[2] 
    
    return(ox, oy, oz, osx, osy, osz, wx, wy, wz)