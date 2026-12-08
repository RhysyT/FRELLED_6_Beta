## Figure setup

This panel enables you to set up basic figures you can show to your friends and family in order to impress them. Or use them in publications, but that's up to you. The functions here have been designed to be deliberately simple, but see the "Advanced camera/animation control" panel if you need more options.

To begin, select a single region.

## Camera controls

Press "Image edit" to set up a new camera for the selected region and display the camera view, or just enter the camera view if the camera already exists. To exit the camera view, rotate the view as normal.

"Clear camera" tells the camera, in no uncertain terms, to bugger off (otherwise known as deleting it).

"FOV" sets the field of view for the camera. By default this will be in Blender units (equivalent though not equal to FITS pixels). Note that this can be changed in the Advanced panel by switching from an orthographic to perspective camera, which will display the field of view in degrees instead.

"Auto" will set the field of view to be something sensible, based on the size of the region and any of its associated components (excluding annotations).

## Render options

The "X/Y/px" sliders set the size of the rendered image (i.e. the figure itself) in pixels. The "Format" dropdown lets you choose between PNG, JPG, and EPS/PostScript (rasterised).

After adjusting all of the options here, including those below, use "Save image" to save the figure to a file.

## Figure and region controls

"Show camera" lets you display the camera in the 3D view so you can select and manipulate it like any other object. By default, cameras are hidden so that you can only control them using the options here and in the Advanced panel, which ensures reproducible results. It also prevents them from just getting in the way of the view.

"Enable blackground": This shows a black background behind the region, which can be useful if you're using print colours instead of the default screen setting (see Figures tab -> "Main display options" panel). 

The following three controls apply to all region axes rather than just those of the selected region :

– "Side labels" : when checked, this removes the axes numerical labels on the top and the right-hand side, reducing them to the bottom and left axes as is more typical in publications.

 – "Label size" controls the size of the region axes title labels, including any colour bar labels. To control the main axes labels, see "Coordinate configuration".

– "Label gap" controls the gap between the numerical labels of region axes and their title labels, including colour bars. No such equivalent control is provided for the main axes.

"Clip FITS" is an extremely useful option, similar to "Region clip" in "FITS Display" -> "Display controls". When checked, the view of the FITS file is clipped to the rectangular bounding box of the region. Unlike "Region clip", this only applies to the camera view. Exiting camera view will restore the full view of the FITS file (if "Region clip" is disabled).

"Hide others" is similar to "Focus on selected" in the "Region/figure management" panel. If checked, all other regions and their components will be hidden from view except the region (and its components) which is currently selected. Unlike "Focus on selected", this only applies during the render.
