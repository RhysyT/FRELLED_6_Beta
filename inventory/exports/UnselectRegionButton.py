# Unselect the currently-specified regions

# Script executed by : FRELLEDAnalysis.py

import bpy

regprefix = bpy.data.scenes['Blender Data'].analysis_props.region_prefix
usercount = bpy.data.scenes['Blender Data'].analysis_props.region_count

# In most cases we can just unselect a single object directly
if usercount > 0:
    obname = regprefix+'_'+str(usercount).zfill(3)+'_RegionWire'
    # If the object exists, unselect it
    if bpy.data.objects.get(obname) is not None:
        bpy.data.objects[obname].select = False

# Special case - if the user sets the count to zero, unselect all
if usercount == 0:
    allregions = getallregions()
    for ob in allregions:
        if regprefix in ob.name:
            ob.select = False     