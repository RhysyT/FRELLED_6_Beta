# Animate ALL THE THINGS!

This deceptively-simple panel enables you to animate EVERYTHING in FRELLED. Well, not quite everything, but a bloody good chunk of it.

The workflow here is quite straightforward :

0) As with the turntable animations, first create a camera using "Image edit" in the "Figure setup" panel.

1) Use the "Frame" slider to decide on the number of the first frame of the animation.

2) Adjust all the values of the parameters you want to animate. This can be pretty much any numerical value in the FRELLED GUIs. A typical example would be the opacity minimum and maximum sliders, so you can animate how the data changes to highlight faint and bright features.


3) When you're happy with all the parameters, press "Set start display".


4) Set "Frame" to be the number of the final frame. Repeat step two, then press "Set end display".

(In fact the order doesn't matter too much here, as long as you choose the values for the start/end displays correctly : if you create the end display first, that's fine.)

REFERENCE NOTE : For a complete list of animatable parameters, see  this gude : ../docs/ANIMATION_ENDPOINT_PARAMETERS.md.

Finally press "Prepare animation" and wait a few seconds while FRELLED prepares its own internal descriptions for how to animate according to your direction. Use the file browser in "Advanced camera/animation control" to set a location to store the rendered images, then simply press "Run animation" to watch the magic happen.

If you make any changes, run "Prepare animation" for them to take effect and then re-run the animation.

NOTE : Since these kinds of animations are typically slower than simple turntable animations, saving directly to an MP4 is disabled and only PNG/JPG image sequences can be output.

Note also the two checkboxes :

- "Animate FITS" : When checked, this will look for a different FITS file for every frame, assuming a numbered suffix (e.g. MySexyFITSFile_00N.fits, where N is the frame number). This will mean exporting each file to PNGs. These PNGs will be deleted during the run, but be aware that this can make the animation process much slower than normal. The advantage is that it means you can animate time series, for example. Note that every FITS file must have the same world coordinates and pixel dimensions.

- "Animate camera" : When checked, allows the camera to be animated. This can use the setup in "Advanced camera/animation control", or alternatively, you can set camera start/end values for linear interpolation. Disabling this disables the rotation (if enabled) from the animation produced here, without losing the camera settings in the GUI.


## Under the bonnet

The above description covers the most typical use cases for this panel. However, there are a few extra details worth mentioning.

### Interpolation
Most values are interpolated linearly between the start and end frame values. The exceptions are when logarithmic scaling or multiplicative intervals in contour plots (see below) are enabled. In these cases, the interpolation is calculated to be a constant multiplicative factor based on how many frames are used.

The advantage of this constant factor rather than a constant step is that this gives a much smaller interval when the values are small. Consider animating a data change from 0.001 to 1.0 in ten frames. This would mean a linear step of 0.0999, almost ten times larger than the initial value. A constant multiple instead requires a factor ~2, which results in much smaller changes for the first frames.

Interpolation when the scaling is set to logarithmic reverts to linear if the values cross zero.

### Maps, surfaces and contours
You can animate these too ! But only in a limited way, with one region per animation and one map per region. Contours and surfaces will be regenerated every frame if their animated values require this, so you can do funky things with wibbly-wobbling isosurfaces or renzograms.

### Re-runs
"Prepare animation" produces an external JSON file which saves all the essential animation parameters. You can load this file in the file browser at the bottom, so if you need to you can resume an animation later on.

### Escaping FRELLED
For the maximum degree of control, it's possible to produce the display files FRELLED needs using an external script. You can use the supplied template in /examples/animate_display.py, or produce your own files and use that script to convert them into the format needed to produce the animation. A complete guide is included in /docs/guides/ANIMATION_DISPLAY_FILES.md. It is STRONGLY recommended to read the guide before proceeding !