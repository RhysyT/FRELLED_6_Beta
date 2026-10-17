# Toggle visibility of selected annotations

# Script executed by : FRELLEDFigures.py

import bpy

FP = bpy.data.scenes['Blender Data'].figures_props

selectedobjects = bpy.context.selected_objects

# If set to hide, then hide the selected annotation object
if FP.toggle_annotations == True:
    for thisob in selectedobjects:
        for annlabel in ['_text', '_beam', '_circle', '_box', '_plus', '_cross', '_arrow', '_beam', '_line']:
            if annlabel in thisob.name:
                thisob.hide = True
                thisob.hide_render = True
    
# If set to reveal, then show all annotation objects
if FP.toggle_annotations == False:
    for thisob in bpy.data.objects:
        for annlabel in ['_text', '_beam', '_circle', '_box', '_plus', '_cross', '_arrow', '_beam', '_line']:
            if annlabel in thisob.name:
                thisob.hide = False
                thisob.hide_render = False    
