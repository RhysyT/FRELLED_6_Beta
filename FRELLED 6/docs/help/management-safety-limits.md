# Safety limits

In this panel you can set limitations on the objects generated within FRELLED to prevent memory issues spiralling out of control. Keeping the number of vertices and objects low, as well as reducing the size of image textures, is important to ensuring a high frame rate in the real time view. 

Exactly what values to use are system-dependent. The defaults here were tested on a 6 GB RTX 2060 GPU. Note the limits on the sliders are soft limits : click to type any value, if you really need to go above the maximum levels.

Most limits are explained in the tooltips, but a few special behaviours are described below

## Heightfield vertex limits

FRELLED displays the FITS data using image planes which consist of four vertices. When heightfields are enabled (2D mode only), the plane is subdivided to give the correct number of vertices to show each pixel. However, very large numbers of vertices will run into memory problems, so a an adjustable limit is enforced to prevent this. Specifically :

– Uncheck "Apply" for heightfields to allow FRELLED to go nuts and subdivide without a care in the world for memory consumption.

– If "Apply" here is enabled, the accompanying slider sets the maximum allowed number of vertices. Raise this value to increase the detail of a height map at the expense of memory usage.

## Segmentation masks, query marker objects

When importing pre-generated segmentation masks, or importing external databases as marker objects, this option lets you restrict how many objects are allowed. At high object numbers Blender's performance drops, independently of the number of vertices in the scene, so loading different components as a single mesh can be significantly less impactful on performance. On the other hand, having separate objects allows for easier manual adjustment. Therefore, when these limits are exceeded, FRELLED prompts the user for how they want to proceed, rather than acting as a strict limit.

## Particles and vectors

Similar to the above, vast numbers of particles and vectors can be imported and maintain a high real time performance frame rate, which is strongly system and scene-dependent. Therefore exceeding this limit triggers a confirmation check as to how to proceed. Note also that loading in large ASCII files can be very much slower than using FITS tables. 

## Survey images

Large image textures can also run into memory issues, especially for the GPU (VRAM) memory used for the real time display. Here you can set the maximum size of the images allowed from external surveys; if a request would return a larger image than this, resolution is adjusted to maintain the maximum. This does not apply to the FITS volume data, but be warned that trying to load very large FITS data sets may experience the same issue !