# Retrieve a named object and set the toggles for its visibility and selectability status (that is, set the buttons based on
# the object's actual status; for the the reverse, use SetObsStatus_func.py)

# Script executed by : FRELLEDDeveloper.py; CreateHeightObjects.py

import bpy

# Simplify syntax
DP = bpy.data.scenes['Blender Data'].develop_props

ob = bpy.data.objects.get(DP.object_name)

if ob is None and DP.object_name != 'None':
    popup('Can\'t find an object with that name', 'Object not found !')
    
if ob is not None:
    print('Confirmed that',ob.name,'does exist. Toggles have been set appropriately. Note that the object may be on a different scene to the one currently visible.')
    if ob.hide == True:
        DP.obvis = False
    if ob.hide == False:
        DP.obvis = True                
        
    if ob.hide_select == True:
        DP.obsel = False
    if ob.hide_select == False:
        DP.obsel = True                
        
    if ob.select == True:
        DP.obstd = True    
    if ob.select == False:
        DP.obstd = False   
        
    if ob == bpy.context.scene.objects.active:
        DP.obact = True
    if ob != bpy.context.scene.objects.active:
        DP.obact = False
        
    bpy.context.scene.update()    