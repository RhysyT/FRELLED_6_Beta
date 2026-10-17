# Get a list of the currently selected regions. Used so we can unselect them during operations and reselect them later

# Script imported as function(s) in ActivateRegionCameraButton.py; ActivateSimpleRegionCameraButton.py; CamerapropsFunc.py;
# DeleteRegionMapButton.py; FontScaleFunc.py; FRELLEDAnalysis.py; FRELLEDFigures.py; GenerateIsos.py; HideAndReveal.py;
# KillRegionCameraButton.py; MakeMap_FluxContours.py; MakeMap_PeakFluxContours.py; MakeMap_Renzo.py; MakeMap_SumFlux.py;
# MakeMap_SumFlux4.py; MakeMap_SumFluxExp1.py; MiriadQuickButton.py; QueryNEDButton.py; QuerySDSSButton.py; 
# RenameRegionButton.py; SelectRegionMapButton.py; ShowFITSFunc.py

import bpy

# Get objects named _RegionWire which are currently selected (cannot select _RegionSolid)
def selectedregions():
    reglist = []
    # Bug in Blender : bpy.context.selected_objects does not work for non-visible objects when run in a script, even though it 
    # works fine in the interactive console. So have to do this the hard way !
    for ob in bpy.data.objects: #bpy.context.selected_objects:
        # Use the "endswith" identifier as some other objects have Region elsewhere in the name
        if ob.name.endswith('_RegionWire') and ob.select == True:
            reglist.append(ob)
            
    return reglist


# Get objects named _RegionWire which are currently unselected (DO NOT get _RegionSolid objects as these are ALWAYS unselected)
def unselectedregions():
    reglist = []
    for ob in bpy.data.objects:
        if ob.name.endswith('_RegionWire') and ob.select == False: # and 'Solid' not in ob.name
            reglist.append(ob)
            
    return reglist


# Simplest case : just get ALL the regions, regardless of any other considerations
def getallregions():
    reglist = []   
    for ob in bpy.data.objects:
        if ob.name.endswith('_RegionWire') or ob.name.endswith('_RegionSolid'):
            reglist.append(ob)
            
    return reglist


# Even simpler than the simplest case : get all selected objects, regions or otherwise
def getselectedobjects():
    oblist = []
    for ob in bpy.data.objects:
        if ob.select == True:
            oblist.append(ob)
            
    return oblist   