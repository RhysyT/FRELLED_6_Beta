# Render the view from the active camera, automatically saving to the /Figures/ subdirectory

# Script executed by : FRELLEDFigures.py

import bpy

# Internal script imported as function
import ViewActiveCam
imp.reload(ViewActiveCam)
from ViewActiveCam import viewfromcamera

# Simplify syntax
CP = bpy.data.scenes['Blender Data'].custom_props
FP = bpy.data.scenes['Blender Data'].figures_props
AP = bpy.data.scenes['Blender Data'].analysis_props

                
# Enable the current active camera view. If there is none, warn the user
iscam = viewfromcamera()
if iscam == False:
    print('No active camera found ! Select a region and then use the "Image edit mode" button to set up a camera')

if iscam == True:
    # Ensure the Figures subdirectory exists
    if os.path.isdir('Figures') == False:
        os.mkdir('Figures')
        
    # Set the figure name based on the camera name and viewing mode
    viewmode = CP.viewmode
    active_cam = bpy.context.scene.camera
    figure_name = (blenddir+'/Figures/'+active_cam.name+'_'+viewmode+'.png')
    bpy.context.scene.render.filepath = figure_name

    # Disable rendering all components from figures apart from this one. This prevents other figures from getting in the way
    nameprefix = active_cam.name.split('_Camera')[0]
    
    # Call the script to create and stores a list of the visibility of all regions so we can restore them later. Use the
    # literal version, which does exactly what we expect, not the special one for viewing mode switching
    exec(bpy.data.texts['GetRegVisLiteral.py'].as_string())
    
    # Before hiding everything, first need to deselect the current region (no need to worry about the others, they're hidden)
    # - otherwise we'll see a coloured outline if using GLSL rendering
    # Use the "get" command because this returns None if not found. Useful as we might want to render a still from the whole
    # cube using the Advanced panel, which doesn't create its own region
    curreg = bpy.data.objects.get(nameprefix+'_RegionWire')
    if curreg is not None:
        curreg.select = False
    
    # Only hide things if we're NOT using the main, region-free camera. This means we can use individual region cameras to
    # show only their associated regions maps, and this special other camera to have everything visible
    if 'MainCube' not in nameprefix:
        print('Hiding everything except',nameprefix)
        for ob in bpy.data.objects:
            if nameprefix not in ob.name:
                # Elsewhere we need to be careful about the names of regions, but here we want to be very liberal with hiding
                # everything
                if '_Region' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                        
                if '_IntegratedFluxContours' in ob.name:
                    ob.hide = True
                    ob.hide_render = True
                if '_VelocityMap' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                        
                if '_FluxMap' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                        
                if '_RGB' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                        
                if '_Renzogram' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                        
                if '_isosurf' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                        
                if '_RegionWireAxes' in ob.name:
                    ob.hide = True
                    ob.hide_render = True     
                if '_text' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                        
                if '_beam' in ob.name:
                    ob.hide = True
                    ob.hide_render = True
                if '_linebeam' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                         
                if '_circle' in ob.name:
                    ob.hide = True
                    ob.hide_render = True
                if '_box' in ob.name:
                    ob.hide = True
                    ob.hide_render = True     
                if '_cross' in ob.name:
                    ob.hide = True
                    ob.hide_render = True     
                if '_plus' in ob.name:
                    ob.hide = True
                    ob.hide_render = True     
                if '_arrow' in ob.name:                   
                    ob.hide = True
                    ob.hide_render = True
                if '_Camera' in ob.name:                   
                    ob.hide = True
                    ob.hide_render = True                                    
                if '_MainEmpty' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                                    
                if '_RotEmpty' in ob.name:
                    ob.hide = True
                    ob.hide_render = True             
                if '_PeakFluxMap' in ob.name:
                    ob.hide = True
                    ob.hide_render = True            
                if '_VelDispMap' in ob.name:
                    ob.hide = True
                    ob.hide_render = True 
                if '_PeakFluxContours' in ob.name:
                    ob.hide = True
                    ob.hide_render = True
        
            # Special case : we want to hide the the CURRENT region's empties. Empties are sometimes useful markers but
            # usually just annoying and we can use annotation objects instead, if needed
            if nameprefix in ob.name:
                if '_MainEmpty' in ob.name:
                    ob.hide = True
                    ob.hide_render = True                                    
                if '_RotEmpty' in ob.name:
                    ob.hide = True
                    ob.hide_render = True 
 
   
    # If OSA is disabled, use OpenGL rendering
    if FP.toggle_OSA == False:
        bpy.ops.render.opengl(write_still = True)
    # If OSA is enabled, use standard render engine
    if FP.toggle_OSA == True:
        bpy.ops.render.render(write_still = True)         


    # Restore other figure visibility. No need to worry about MainCube camera case here - it doesn't hide anything so won't
    # change the visibility status, and by default we want everything visible anyway. It's ONLY at render time we need to
    # automatically hide stuff.
    for ob in bpy.data.objects:
        if nameprefix not in ob.name:
            # Using this suffix with unhide all the axes. We'll correct for the regions themselves properly below.
            if '_Region' in ob.name:
                ob.hide = False
                ob.hide_render = False                        
            if '_IntegratedFluxContours' in ob.name:
                ob.hide = False
                ob.hide_render = False
            if '_VelocityMap' in ob.name:
                ob.hide = False
                ob.hide_render = False                        
            if '_FluxMap' in ob.name:
                ob.hide = False
                ob.hide_render = False                        
            if '_RGB' in ob.name:
                ob.hide = False
                ob.hide_render = False                        
            if '_Renzogram' in ob.name:
                ob.hide = False
                ob.hide_render = False                        
            if '_isosurf' in ob.name:
                ob.hide = False
                ob.hide_render = False                        
            if '_RegionWireAxes' in ob.name:
                ob.hide = False
                ob.hide_render = False 
            if '_text' in ob.name:
                ob.hide = False
                ob.hide_render = False                        
            if '_beam' in ob.name:
                ob.hide = False
                ob.hide_render = False
            if '_linebeam' in ob.name:
                ob.hide = False
                ob.hide_render = False                     
            if '_circle' in ob.name:
                ob.hide = False
                ob.hide_render = False     
            if '_box' in ob.name:
                ob.hide = False
                ob.hide_render = False     
            if '_cross' in ob.name:
                ob.hide = False
                ob.hide_render = False     
            if '_plus' in ob.name:
                ob.hide = False
                ob.hide_render = False     
            if '_arrow' in ob.name:                   
                ob.hide = False
                ob.hide_render = False 
            if '_Camera' in ob.name:                   
                ob.hide = False
                ob.hide_render = False    
            if '_MainEmpty' in ob.name:
                ob.hide = False
                ob.hide_render = False                                    
            if '_RotEmpty' in ob.name:
                ob.hide = False
                ob.hide_render = False 
            if '_PeakFluxMap' in ob.name:
                ob.hide = False
                ob.hide_render = False            
            if '_VelDispMap' in ob.name:
                ob.hide = False
                ob.hide_render = False 
            if '_PeakFluxContours' in ob.name:
                ob.hide = False
                ob.hide_render = False
            
        # Special case : unhide the the CURRENT region's empties, just so they can be seen in the viewport for aiding the
        # camera orientation
        if nameprefix in ob.name:
            if '_MainEmpty' in ob.name:
                ob.hide = False
                ob.hide_render = False                                    
            if '_RotEmpty' in ob.name:
                ob.hide = False
                ob.hide_render = False 

    
    # Restore the region visibilities as set before rendering. This will restore the wire and solid regions correctly            
    reglistvis = ast.literal_eval(bpy.data.scenes['3D']['RegListVis'])
    for entry in reglistvis:
        obj = bpy.data.objects[entry[0]]
        vis = entry[1]
        hdr = entry[2]
        obj.hide = vis
        obj.hide_render = hdr                    

# Re-select the current region if present
if curreg is not None:
    curreg.select = True