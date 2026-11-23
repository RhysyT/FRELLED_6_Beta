# Fly, my pretties !
If you're already familiar with creating maps from [FRELLED regions](../help/analysis-regions.md), turning them into presentation-quality figures is straightforward. The "FITS Figures" tab provides the tools for turning maps suitable for quick inspection into nicer things you can put in a slideshow, or even in a publication.

## Making a figure
First, set up a region and create a map of some sort. For this example, here's a peak flux map of part of M33 :
![M33 Peak Flux](M33PeakFlux.png)
Note that I deliberately disabled the view of the FITS file itself here ("Show FITS" in the ["Display controls" panel](../help/display-controls.md))  but this isn't strictly necessary, as we'll see a bit later. I also generated axes around the region itself (region axes are generated just like any other map) so that I'm not just showing a random patch of the FITS file without any context.

Next, open the Figures tab. The first thing to decide on is whether we're going to show this on a screen or in print. We can select this option using the first panel :
![Figures display options](figures-display.png)
The default "Screen" option shows the familiar black background with white axes and text. "Print" inverts this to save on ink. You can also choose a different font here, if you prefer something more formal like Times New Roman.

Next, the fun part. If you just want to display the map as-is, you can skip this part. If, however, you think your figure needs something more than just axes and an image, have a look at the "Region annotations" panel :
![Figure annotations](figures-annotate.png)
These work essentially like maps. Select a region and then place the 3D cursor where you want the annotation to appear (be sure to check its true 3D position by rotation around, so that the cursor is definitely within the region). Then choose the annotation you want to add, e.g. text (controlled by the accompanying entry field) or a symbol and press "Add" when ready. You can control the scale of the feature directly with the "Scale" slider here; as with the maps themselves, the region needs to be selected for this to work, not the annotation itself.
![M33 Peak flux annotated](M33PeakFlux_Annotated.png)
Finally we can save the figure to a file. For this we need the "Figure setup" panel :
![Figure setup](figure-setup.png)
Begin by pressing "Image setup". This creates a virtual camera inside Blender and switches to its view. The camera position and field of view are automatically chosen to be something sensible, though you can adjust this with the FOV setting with the slider or refresh the automatic value with" Auto".  A few other options here allow you to configure the region axes labels. 

To exit the camera view, rotate the view as normal. Pressing "Image edit" again will take you back to that camera view without altering its existing settings.

If you want to show the FITS data itself rather than a map, you can control that here. Ensure that "Show FITS" is enabled in the "Display controls" panel. With "Clip FITS" enabled here, this will clip the view of the FITS file to show only that data enclosed by the 3D region (shown here overlaid on an SDSS RGB image of the same area).
![M33 volumetric small region](M33VolumetricSample.png)
Finally, "Save image" does exactly what it sounds like, opening a browser for you to specify where to save the file.

## Making a simple animation
You can set up a simple "turntable" animation using the [animation controls panel](../help/figures-animation.md), which also provides some more advanced camera controls :
![Animation controls](AnimationControls.png)
Here you can toggle between an orthographic and perspective-enabled camera. Perspective mode changes the FOV (in the ["Figure setup" panel](../help/figures-image.md) above) from pixels to degrees, and you may need to also adjust the "Distance" parameter to change the camera's line-of-sight distance to the region. Set is altitude can give a better view of the data. The Azimuth parameter isn't much use in an animation, but can be helpful for making a still figure.

To enable camera rotation, change the "Frames/turn" to something other than zero. At the default "Frames/s" value of 25, 250 frames per turn would mean that one rotation takes ten seconds to complete. Before rendering the animation, change the "Movie location" to somewhere sensible (this option also lets you set the output format). "Render camera animation" will then actually generate the video.