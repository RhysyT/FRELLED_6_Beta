# Tips for Improving FRELLED Performance
If even the supplied example M33 file has a laggy or sluggish display, there are a few things you can do to improve things. Don't be too alarmed if the M33 file is much smaller than the data you'd actually like to analyse : some of the methods here can bring substantial gains, and performance doesn't necessarily scale linearly with data size. 

## Use a smaller window
Resizing the Blender window means a smaller screen area is used for graphical display, which can already give a nice performance boost. To keep this window size, open Blender in a new session. Without loading any FITS data, resize the window to your preferred size, then do File → Defaults → "Save startup file".

## Rendering resolution 
A slightly more sophisticated approach to ensure a performance increase is in the FITS Management tab → [Encoding and performance controls panel](../help/management-encoding.md). Ignore the encoding precision options  : they affect disk space, but bring relatively small gains for real time frames per second (FPS). Instead, go to "Viewport pixel size" and pick 2, 4, or 8. These reduce the size of the real time rendered image by the corresponding factor, i.e. 2 means to show an image at half the nominal resolution, 4 means one quarter, and 8 means one eighth. This is actually only visible when transforming the image. After any transform operation (pan, zoom, rotate) the image will update to full resolution.

The higher the value you use here, the poorer the image quality during the transform. Typically, 2 gives perfectly acceptable results with substantially improved FPS. 4 may be acceptable and brings larger performance benefits, but 8 looks hideous. Avoid that unless you have no other choice.

## Use a different renderer
Also in the Encoding controls panel, try setting "Direct GPU" as the renderer. This should be the default option, though certain operations will change it, so it's worth checking in case you've switched to Eevee by mistake. "Eevee" is the all-singing, all-dancing rendering system written by the Blender developers. It's terrifyingly powerful, but not optimised for the display settings FRELLED uses. 

The Direct GPU is a custom-written renderer that significantly improves performance, though it doesn't support all possible viewing conditions. For this reason, FRELLED will switch to Eevee as and when required, though exactly how it does this depends on the circumstance :
- If you switch to 2D mode, FRELLED will quietly (that is, automatically but with an on-screen notification) change to Eevee
- The [multi-volume panel](../help/display-volumes.md) has a manual renderer selector (you can use this an alternative to the Encoding panel) since true multi-volume requires Eevee, but it won't automatically change the setting for you
- A few other more niche cases (Blender's shading mode, VR display) will raise a confirmation popup for selecting which renderer to work. 

Hence, checking which renderer you're actually using is a good idea, though chances are you're in Direct GPU mode anyway.

## Import controls
By default, FRELLED exports the data into slices along the three orthogonal axes and loads them all. In the [Advanced import controls panel](../help/display-import.md), you can directly set what's actually done behind the scenes. Disabling the exported projections will reduce the time needed to create the image FRELLED needs to display the data, but doesn't directly help with FPS. For that, try disabling one or two of the imported projections. Note that FRELLED's display gives best performance when viewing the data close to edge-on.

An even easier method is to use the "Quick preview" option in the [Main data controls panel](../help/display-main.md). This loads the data with the specified settings but only for the shortest projection, i.e. the one that should use the least system resources. 

## Sparse sampling
Another option in the "Advanced import controls" section is the sparse factor. This sets how much of the data is loaded for display. By default, the factor of zero means to load everything. A value of 1 means to reduce the number of image planes (e.g. channels) according to the size of the shortest axis. 

For example, if a cube has dimensions of 100x100x50 (where the latter is the number of channels), the default behaviour would be to load all 50 channels, but 100 P–V diagrams in the other axes. Using sparse 1 would only load 50 images in each P–V axis, striding across (skipping) every other image. Higher factors increase the striding further. This can give substantial performance gains, often without noticeably affecting image quality, though this does depend on the nature of the data set.

## All of the above
You can combine all of the above options ! If you reduce the window size, lower the render resolution, use the Direct GPU render, _and_ enable sparse sampling, the performance increase can be fairly described as "massive" and the reduction in image quality usually quite acceptable. On most modern systems with shared GPUs, none of this is likely to be necessary, though Linux users in particular might want to check for the latest GPU driver. But you'll have to experiment to see what works best for you.

## 2D mode
A somewhat nuclear option is to abandon 3D mode altogether and just stick to 2D mode. This uses far less system resources since only one image is displayed at a time. Basically if your system can run Paint, it should be able to handle this. It's far from ideal, but it's better than nothing.