# Change colour of selected annotation objects

# Script executed by : FRELLEDFigures.py

import bpy

FP = bpy.data.scenes['Blender Data'].figures_props

selectedobjects = bpy.context.selected_objects

for thisob in selectedobjects:
    for annlabel in ['_text', '_beam', '_circle', '_box', '_plus', '_cross', '_arrow', '_beam']:
        if annlabel in thisob.name:
            # Give the annotation the material. First check if it exists :
            annmat = bpy.data.materials.get(thisob.name)
            # If it doesn't, create it
            if annmat == None:
                annmat = bpy.data.materials.new(thisob.name)
            # Set it to be shadeless and of the colour specified in the box
            annmat.use_shadeless = True
            annmat.diffuse_color = FP.annotation_colour
            
            # Remove all materials from the object, just in case something went wrong
            thisob.data.materials.clear() 
            # Assign the correct material   
            thisob.data.materials.append(annmat)