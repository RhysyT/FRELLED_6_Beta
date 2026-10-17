# Deletes the specified map for the selected region. Same basic procedure as SelectRegionMapButton.py.

# Script executed by : FRELLEDAnalysis.py 

import bpy

# Internal script imported as function
import GetRegList
imp.reload(GetRegList) 
from GetRegList import selectedregions

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
AP = bpy.data.scenes['Blender Data'].analysis_props

# Want to ensure objects are removed from both scenes
currentscname = bpy.context.scene.name
currentscene = bpy.data.scenes[currentscname]
if currentscname == '2D':
    otherscene = bpy.data.scenes['3D']
if currentscname == '3D':
    otherscene = bpy.data.scenes['2D']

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
    if AP.map_type != 'renzo' and AP.map_type != 'iso':
        if bpy.data.objects.get(mapname) is not None:
            thismap = bpy.data.objects[mapname]
            thismap.name = '*****'
            try:
                currentscene.objects.unlink(thismap)
            except:
                pass
            try:
                otherscene.objects.unlink(thismap)
                otherscene.update()
            except:
                pass
        
        # Warn the user in the terminal if the map doesn't exist
        if bpy.data.objects.get(mapname) is None:
            print('Tried to delete',mapname,'but it doesn\'t exist. Oh well, never mind.')
            
    # Slightly different for renzograms, isosurfaces, and axes, which all have additional suffixes. For these we need to go 
    # through every object in the file
    if AP.map_type == 'axes':
        mapname = CP.viewmode+regname+'RegionWireAxes'
    
    if AP.map_type == 'renzo' or AP.map_type == 'iso' or AP.map_type == 'axes':
        for ob in bpy.data.objects:
            if mapname in ob.name:
                thismap = ob
                thismap.name = '*****'
                try:
                    currentscene.objects.unlink(thismap)
                except:
                    pass
                try:
                    otherscene.objects.unlink(thismap)
                    otherscene.update() 
                except:
                    pass                             

# Deselect everything, then reselect the regions we had initially
bpy.ops.object.select_all(action='DESELECT')
for ob in reglist:
    ob.select = True     