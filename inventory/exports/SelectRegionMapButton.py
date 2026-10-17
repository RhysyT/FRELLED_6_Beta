# Select the specified map of the selected regions

# Script executed by : FRELLEDAnalysis.py

import bpy

# Internal script imported as a function
import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Get list of selected regions
reglist = selectedregions()

# Deselect everything, so we'll only select the map we want
bpy.ops.object.select_all(action='DESELECT')

# To get the full name of the object we want to select, we'll need the prefix (which we get from the region directly) and the
# suffix from the requested map type

# Get the suffix :
if AP.map_type == 'flux':
    regsuffix = 'FluxMap'
if AP.map_type == 'velocity':
    regsuffix = 'VelocityMap'
if AP.map_type == 'disp':
    regsuffix = 'VelDispMap'                    
if AP.map_type == 'sdss':
    regsuffix = 'RGB'         
if AP.map_type == 'fluxcont':
    regsuffix = 'IntegratedFluxContours' 
# For renzograms, isosurfaces and axes, we don't actually use the suffix, but syntactically it must be set
if AP.map_type == 'renzo':
    regsuffix = 'Renzogram'
if AP.map_type == 'iso':
    regsuffix = 'isosurf'
if AP.map_type == 'axes':
    regsuffix = 'axes'
if AP.map_type == 'pflux':
    regsuffix = 'PeakFluxMap'
if AP.map_type == 'pfluxc':
    regsuffix = 'PeakFluxContours'                 

# Prefix varies from region to region
for ob in reglist:
    regname = ob.name.split('Region')[0]  # Will give us a trailing _    
    mapname = regname+regsuffix
    
    # For most cases we now have the entire object name so can select it directly
    if AP.map_type != 'renzo' and AP.map_type != 'iso' and AP.map_type != 'axes':
        if bpy.data.objects.get(mapname) is not None :
            bpy.data.objects[mapname].select = True
        
        # Warn the user in the terminal if the map doesn't exist
        if bpy.data.objects.get(mapname) is None:
            print('Tried to select',mapname,'but it doesn\'t exist. Oh well, never mind.')
            
    # Slightly different for renzograms, isosurfaces, and axes which have additional suffixes. For these we need to go through
    # every object in the file
    if AP.map_type == 'renzo' or AP.map_type == 'iso':
        for ob in bpy.data.objects:
            if mapname in ob.name and '_RenzogramColourBarLabel' not in ob.name:
                ob.select = True
                
    if AP.map_type == 'axes':
        mapname = bpy.data.scenes['Blender Data'].custom_props.viewmode+regname+'RegionWireAxes'
        print('Looking for',mapname)
        # Need an independent variable to check if the object is selected - if we use the status as a check, the next check
        # risks setting it back
        selectionstate = None
        
        for ob in bpy.data.objects:              
            # We also need to ensure that axes can't be selected by the user. So make them unselectable before altering status
            if mapname in ob.name:
                print('Found',ob.name)
                selectionstate = ob.select
                ob.hide_select = False
            
                if selectionstate == True:
                    ob.select = False
                    ob.hide_select = True
                
                if selectionstate == False:
                    ob.select = True
                    ob.hide_select = True    