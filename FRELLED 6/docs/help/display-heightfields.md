# Heightfield display help

Heightfields, also known as displacement maps or height maps, are only available in 2D mode. When enabled, the images are displaced orthogonally to their planes by an amount proportional to their data value, scaled according to the noise level in each slice.

## Height function and scale

Use the dropdown menu to select whether the data is scaled using a linear, logarithmic, or square root function. The "Scale factor" slider then multiplies how this is shown in the 3D viewpoint. Larger values enhance the displacement while smaller values reduce it.

## Mesh detail and viewing direction

Heightfields are limited by default to one million vertices. If the image is larger than this, the resolution is reduced to maintain the limit to prevent memory issues. You can adjust this setting in the "FITS Management" tab "Safety limits" panel. Higher vertex numbers mean better resolution but can cause a performance drop in the real time view.

The "Lock projection" button prevents FRELLED from automatically switching views when rotating around the FITS data. This makes it much easier to zoom in on particular features to inspect them in close-up.

When the "Generate / enable" button is deactivated, the image plane is restored to its simpler four-vertex form.
