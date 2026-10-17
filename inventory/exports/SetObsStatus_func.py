# Set the named object status (visibility, selectability, active) depending on the toggle buttons

# Script executed by : FRELLEDDeveloper.py

import bpy

# Simplify syntax
DP = bpy.data.scenes['Blender Data'].develop_props
    
ob = bpy.data.objects.get(DP.object_name)
    
if ob is not None and DP.object_name != 'None':  
    if DP.obvis == False:
        ob.hide = True
    if DP.obvis == True:
        ob.hide = False 

    if DP.obsel == False:  
        ob.hide_select = True              
    if DP.obsel == True:  
        ob.hide_select = False                
            
    if DP.obstd == True:
       ob.select = True 
    if DP.obstd == False:
       ob.select = False                 
    
    # Set the object to be active if True       
    if DP.obact == True:
        bpy.context.scene.objects.active = ob 
    # If the toggle says the object shouldn't be active, but it actually is, then default to having no active object
    if DP.obact == False and bpy.context.scene.objects.active == ob:
        bpy.context.scene.objects.active = None   
    # Leave the other case (object shouldn't be active, something else is active) alone. This should preserve the existing
    # active object as active     
            
if DP.object_name == 'None':
    if DP.obact == True:
        bpy.context.scene.objects.active = None 