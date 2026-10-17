# Saves all the major settings from the Figures tab to a file

# Script executed by : FRELLEDFigures.py

import bpy

# Simplify syntax
FP = bpy.data.scenes['Blender Data'].figures_props

# Open the file for writing
figurefile = open(FP.preset_fullfilename, 'w')

figurefile.write('Background colour = '+str(FP.back_colour.r)+','+str(FP.back_colour.g)+','+str(FP.back_colour.b)+'\n')
figurefile.write('Show grid = '+str(FP.toggle_grid)+'\n')
figurefile.write('Grid colour = '+str(FP.grid_colour.r)+','+str(FP.grid_colour.g)+','+str(FP.grid_colour.b)+'\n')
figurefile.write('Axes selectable = '+str(FP.toggle_axes_select)+'\n')
figurefile.write('Axes colour = '+str(FP.axes_colour.r)+','+str(FP.axes_colour.g)+','+str(FP.axes_colour.b)+'\n')
figurefile.write('Annotation type = '+str(FP.annotation_menu)+'\n')
figurefile.write('Annotation colour = '+str(FP.annotation_colour.r)+','+str(FP.annotation_colour.g)+','+str(FP.annotation_colour.b)+'\n')
figurefile.write('Annotation scale = '+str(FP.annotation_scale)+'\n')
figurefile.write('Annotation text = '+str(FP.annotation_text)+'\n')

figurefile.close()