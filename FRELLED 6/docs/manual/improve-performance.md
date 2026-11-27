# Tips for Improving FRELLED Performance
If even the supplied example M33 file has a laggy or sluggish display, there are a few things you can do to improve things. Don't be too alarmed if the M33 file is much smaller than the data you'd actually like to analyse : some of the methods here can bring substantial gains, and performance doesn't necessarily scale linearly with data size. (fps)

## Encoding controls
The simplest way to ensure a performance boost is in the FITS Management tab -> [Encoding and performance controls panel](../help/management-encoding.md). Ignore the encoding precision options  : they affect disk space, but bring relatively small gains for real time frames per second (FPS). Instead, go to "Viewport pixel size" and pick 2, 4, or 8. These reduce the size of the real time rendered image by the corresponding factor, i.e. 2 means to show an image at half the nominal resolution, 4 means one quarter, and 8 means one eighth. This is actually only visible when transforming the image. After any transform operation (pan, zoom, rotate) the image will update to full resolution.

The higher the value you use here, the poorer the image quality during the transform. Typically, 2 gives perfectly acceptable results with substantially improved FPS. 4 may be acceptable and brings larger performance benefits, but 8 looks hideous. Avoid that unless you have no other choice.

## Import controls
By default, FRELLED exports the data into slices along the three orthogonal axes and loads them all. In the [Advanced import controls panel](../help/display-import.md), you can directly set what's actually done behind the scenes. Disabling the exported projections will reduce the time needed to create the image FRELLED needs to display the data, but doesn't directly help with FPS. For that, try disabling one or two of the imported projections. Note that FRELLED's display gives best performance when viewing the data close to edge-on.

An even easier method is to use the "Quick preview" option in the [Main data controls panel]((../help/display-main.md). This loads the data with the specified settings but only for the shortest projection, i.e. the one that should use the least system resources. 

## Sparse sampling
Another option in the "Advanced import controls" section is the sparse factor. This sets how much of the data is loaded for display. By default, the factor of zero means to load everything. A value of 1 means to reduce the number of image planes (e.g. channels) according to the size of the shortest axis. 

For example, if a cube has dimensions of 100x100x50 (where the latter is the number of channels), the default behaviour would be to load all 50 channels, but 100 P–V diagrams in the other axes. Using sparse 1 would only load 50 images in each P–V axis, striding across (skipping) every other image. Higher factors increase the striding further. This can give substantial performance gains, often without noticably affecting image quality, though this does depend on the nature of the data set.

## 2D mode
A somewhat nuclear option is to abandon 3D mode altogether and just stick to 2D mode. This uses far less system resources since only one image is displayed at a time. Basically if your system can run Paint, it should be able to handle this. It's far from ideal, but it's better than nothing.