# Loads preset values for the major settings in the Figures tab

# Script executed by : FRELLEDFigures.py

import bpy

# Simplify syntax
FP = bpy.data.scenes['Blender Data'].figures_props

# Open the file to read in parameters. Load in everything sequentially. Assumes everything is in the proper order !
figurefile = open(FP.preset_fullfilename, 'r')

# Background colour
back_colour = figurefile.readline().splitlines()[0].split(' = ')[1]
back_colour_r = float(back_colour.split(',')[0])
back_colour_g = float(back_colour.split(',')[1])
back_colour_b = float(back_colour.split(',')[2])
FP.back_colour = Vector((back_colour_r, back_colour_g, back_colour_b))

# Show grid toggle
toggrid = figurefile.readline().splitlines()[0].split(' = ')[1]
FP.toggle_grid = True if toggrid == 'True' else False

# Grid colour
grid_colour = figurefile.readline().splitlines()[0].split(' = ')[1]
grid_colour_r = float(grid_colour.split(',')[0])
grid_colour_g = float(grid_colour.split(',')[1])
grid_colour_b = float(grid_colour.split(',')[2])
FP.grid_colour = Vector((grid_colour_r, grid_colour_g, grid_colour_b))

# Selectable axes toggle
selectaxtog = figurefile.readline().splitlines()[0].split(' = ')[1] 
FP.toggle_axes_select = True if selectaxtog == 'True' else False

# Axes colour
axes_colour = figurefile.readline().splitlines()[0].split(' = ')[1]
axes_colour_r = float(axes_colour.split(',')[0])
axes_colour_g = float(axes_colour.split(',')[1])
axes_colour_b = float(axes_colour.split(',')[2])
FP.axes_colour = Vector((axes_colour_r, axes_colour_g, axes_colour_b))

# Annotion type
FP.annotation_menu = figurefile.readline().splitlines()[0].split(' = ')[1] 

# Annotation colour
annotation_colour = figurefile.readline().splitlines()[0].split(' = ')[1]
annotation_colour_r = float(annotation_colour.split(',')[0])
annotation_colour_g = float(annotation_colour.split(',')[1])
annotation_colour_b = float(annotation_colour.split(',')[2])
FP.annotation_colour = Vector((annotation_colour_r, annotation_colour_g, annotation_colour_b))

# Annotation scale
FP.annotation_scale = float(figurefile.readline().splitlines()[0].split(' = ')[1])

# Annotation text
FP.annotation_text = figurefile.readline().splitlines()[0].split(' = ')[1] 

figurefile.close()