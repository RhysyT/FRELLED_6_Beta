# Heightfield display help

Heightfields, also known as displacement maps or height maps, are only available in 2D mode. When enabled, the images are displaced orthogonally to their planes by an amount proportional to their data value, scaled according to the noise level in each slice.

## Height function and scale

Use the dropdown menu to select whether the data is scaled using a linear, logarithmic, or square root function. The "Scale factor" slider then multiplies how this is shown in the 3D viewpoint. Larger values enhance the displacement while smaller values reduce it.

## Mesh detail and viewing direction

FRELLED displays the data using image planes which consist of four vertices. When heightfields are enabled, the plane is subdivided to give the correct number of vertices to show each pixel. However, very large numbers of vertices will run into memory problems, so a an adjustable limit is enforced to prevent this. Specifically :
– Uncheck "Limit vertices" to allow FRELLED to go nuts and subdivide without a care in the world for memory consumption.
– If "Limit vertices" is enabled, the accompanying slider sets the maximum allowed number of vertices. Raise this value to increase the detail of a height map at the expense of memory usage.

The "Lock projection" button prevents FRELLED from automatically switching views when rotating around the FITS data. This makes it much easier to zoom in on particular features to inspect them in close-up.

When the "Generate / enable" button is deactivated, the image plane is restored to its simpler four-vertex form.
