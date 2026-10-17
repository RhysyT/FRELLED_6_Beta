# Update the thickness of an existing contour

# Script executed by : FRELLEDAnalysis.py

import bpy

AP = bpy.data.scenes['Blender Data'].analysis_props

# Only work if object is selected and a contour. Have to check all objects for selection state, due to Blender bug
for ob in bpy.data.objects:
    if ob.select == True:
        if '_PeakFluxContours' in ob.name or '_IntegratedFluxContours' in ob.name or '_Renzogram' in ob.name:
            contourmesh = ob.data
			
            if len(contourmesh.vertices[:]) > 0:   
                # Set the vertex radius, which controls the contour thickness
                for v in ob.data.skin_vertices[0].data:
                    v.radius[:] = (AP.cthk,AP.cthk)