# Hide or reveal regions and their components

# Script imported as function(s) in FRELLEDFigures.py

import imp
import bpy

import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions
from GetRegList import unselectedregions

# User supplies hidestatus (True = hide, False = show), invert (True = apply to every other region, False = apply to this
# region), useall (for revealing everything)
# The function is called by buttons, so there's no chance of ever calling unviable combinations of parameters
def showandtell(hidestatus, invert, useall):
    
    # Set an empty list so the loop below will be syntactically correct if there are no regions selected
    regionstocheck = []
	
    # If invert is True, use all the unselected regions provided at least one is selected (otherwise it would hide everything)
    if invert == True:
        selected = selectedregions()
        if len(selected) >= 1:
            regionstocheck = unselectedregions()

    # If invert is False, use all the selected regions
    if invert == False:
        regionstocheck = selectedregions()

    # If useall is True, override everything else, we'll want to show the whole lot
    if useall == True:
        hidestatus = False
        regionstocheck = selectedregions()+unselectedregions()
	
	
    for thisregion in regionstocheck:
        regionprefix = thisregion.name.split('_RegionWire')[0]
 
        for thisob in bpy.data.objects:
            if regionprefix in thisob.name:
                # Anotations
                for annlabel in ['_text', '_beam', '_circle', '_box', '_plus', '_cross', '_arrow', '_beam', '_line']:
                    if annlabel in thisob.name:
                        thisob.hide = hidestatus
                        thisob.hide_render = hidestatus
                
                # Maps
                for maplabel in ['_IntegratedFluxContours', '_VelocityMap', '_VelDispMap', '_FluxMap', '_RGB', '_Renzogram', '_isosurf', '_PeakFluxMap', '_PeakFluxContours']:
                    if maplabel in thisob.name:
                        thisob.hide = hidestatus
                        thisob.hide_render = hidestatus                        

                # Regions and axes
                for otherlabel in ['_Region', '_RegionWireAxes']: 
                    if otherlabel in thisob.name:                 
                        thisob.hide = hidestatus
                        thisob.hide_render = hidestatus
                        
                # Cameras
                for camlabels in ['_Camera', '_MainEmpty', '_RotEmpty']:
                    if camlabels in thisob.name:                 
                        thisob.hide = hidestatus
                        thisob.hide_render = hidestatus                
                        
                # Special case of solid regions. If we're unhiding things, these should stay hidden, otherwise we risk hiding 
                # all the components
                if hidestatus == False:
                    if 'Solid' in thisob.name:
                        thisob.hide = True                        