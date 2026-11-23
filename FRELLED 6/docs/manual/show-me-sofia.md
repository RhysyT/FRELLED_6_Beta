# Send in SoFiA
If you've tried visual source-finding and decided it wasn't for you, fair enough. But you might still want to use FRELLED to visually compare your data with algorithmic extractors like [SoFiA](https://astro.tobias-westmeier.de/tools_software_sofia.php). Here we'll look at how to import a SoFiA mask file into FRELLED and then how to load in more generic catalogues.

## Run SofiA on your cube
Configuring SoFiA to find the sources you're interested in depends entirely on the nature of the data and the sources, so that's up to you. Ensure that you set `output.writeMask = True` to produce the required mask file (generally named _*_mask.fits_). The mask file will be a FITS cube where undetected pixels are set to zero and all detected pixels are set to integer values. The integer value is the SoFiA source ID number.

## Load its mask file
First, create a region just like when doing visual source finding. But this time you need to use a special kind of region : the Whole Cube region. You can select this from the drop-down menu with the default "Cuboid".
![Region setup](RegionSetup.png)
The Whole Cube region has special functionality. It automatically changes the region name, centres the cursor in the middle of the cube, and creates a wireframe **\[CHECK\]** region of the same dimensions as the whole cube. This will allow you to load the SoFiA mask data for the whole cube.

Next, go to the "Region mapping" panel and set the map type to _Pregenerated segmentation map_ :
![SoFiA Setup](SettingUpSofia.png)
This configures FRELLED to load the data from an external file, which you can specify using the file browser. There are no other options to configure here. Just press "Generate" and it will load.  In this case, the mask file is loaded a a special kind of isosurface. Each segment – that is, each part of the file where the integer value is greater than zero – will be plotted as a separate isosurface object. This means you can overlay the full SoFiA detections on the volumetric FITS data.

## Other ways to import offline catalogues
What if you don't want to use SoFiA ? Other segmentation maps will work just as well, but you might also want to load a simple catalogue. You can load these from the "Region setup" panel using the "Import" button, which opens a file selector. One obvious use is to load files exported from FRELLED itself, but the syntax of these is rather complicated. Simpler structures are also supported. In pixel coordinates :

\#Name Xpixel Ypixel Zpixel SizeX SizeY SizeZ

One pitfall to watch out for. FRELLED reverses the conventional Blender Z/Y axes because this makes navigation considerably easier. If you find that the sources appear to be in completely the wrong place, try reversing the Z/Y axes columns.

And in world coordinates :

\#Name, RA, Dec, Velocity, VelWidth

Where velocity and velocity width are interpreted in the current [spectral coordinate convention](../help/analysis-coordinates.md). 

In both cases, lines beginning with a hashtag are treated as comments and ignored, and both load cuboid regions and do not account for any rotation. The more complex syntax of FRELLED's native export allows for region geometry, including shape and rotation – see the [technical guide](technical-mask-files.md) for full details. 