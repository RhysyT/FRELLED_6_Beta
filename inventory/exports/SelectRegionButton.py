# Select the region specified in the GUI

# Script executed by : FRELLEDAnalysis.py

import bpy

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

regprefix = AP.region_prefix
usercount = AP.region_count

CP = bpy.data.scenes['Blender Data'].custom_props

# In most cases we can just select a single object directly
if usercount > 0:           
    obname = regprefix+'_'+str(usercount).zfill(3)+'_RegionWire'
    # We need to determine the current selection state before adjusting it, otherwise we risk always setting or unsetting 
    # rather than toggling
    selectionstate = None
    
    # If the object exists, get its current selection status
    if bpy.data.objects.get(obname) is not None:
        selectionstate = bpy.data.objects[obname].select
    
    # Now invert that status. We need selectionstate as an independent variable, as this doesn't change when we alter the 
    # status itself      
    if selectionstate == True:
        bpy.data.objects[obname].select = False
    if selectionstate == False:
        bpy.data.objects[obname].select = True          
        
    # If the object does not exist, inform the user
    if bpy.data.objects.get(obname) is None:   
        popup('The object '+str(obname)+' was not found in the current scene. Maybe try switching between 3D/2D mode ?', "Object not found !")
        print('Object '+str(obname)+' not found. It might be on a different scene or named improperly. FRELLED expects object names of the format Name_XXX_Region.')
        

# Special case - if the user sets the count to zero, select all
if usercount == 0:
    for ob in bpy.data.objects:
        # Have to add the intervening underscore, otherwise objects with the same initial prefix will ALL be selected
        if regprefix+'_' in ob.name and ob.name.endswith('_RegionWire'):
            
            # Need to know whether the status has been changed already, otherwise the status will just flip back again straight
            # away
            changed = False
            
            if ob.select == True and changed == False:
                ob.select = False
                changed = True
                
            if ob.select == False and changed == False:
                ob.select = True
                changed = True