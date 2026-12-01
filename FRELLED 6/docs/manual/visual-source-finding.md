# Visual source finding
Finding sources by eye is one of FRELLED's main reasons to exist. Yes, technically you can do this in _[kvis](https://www.atnf.csiro.au/computing/software/karma/)_, but just you try doing that whilst having to record the source positions by hand. It's a fate worse than death. FRELLED provides specialist tools for both locating sources and analysing them, as well as hiding them from view so you can keep searching without the known sources cluttering the view.

## Locate the source
Identifying the source is the bit you have to do yourself. Adjust the display settings as needed to enhance faint signals or suppress them. Exactly how you do this depends on your specific data set, but once you've found the source by eye, FRELLED can help you locate it more precisely. Refer to the lower part of the [Navigation panel](../help/analysis-navigation.md) :
![Navigation extract](Navigation-small.png)

### Manual method
Since source identification needs to be a rather exact process, using the "Views" buttons is extremely useful here. The XY/XZ/ZY buttons set the view to those exact projections, e.g. in XY you'll normally have the sky projection, with the view exactly orthogonal to the channel maps. This means you can place the cursor across the plane of the sky without moving it at all in the spectral axis.
Having located the source in one projection, switch to at least one other projection and do the same thing. That should ensure you've positioned the cursor at the correct 3D coordinates of the source.

### Assisted method
You can make life a good deal easier for yourself by using the "Peak cursor" button. Switch to any of the exact projection views and place the cursor at the position of the source, then press "Peak cursor". This will now position the cursor at the position of the peak flux value along the current line of sight. If you rotate the view slightly off-axis, it will use the line of sight based on the nearest major projection.

Using "Peak cursor" is extremely powerful. The only disadvantage is that if there are stronger sources along the line of sight, it will identify those instead. For very weak sources, or cubes which are especially noisy, parts of the noise may dominate over the real signals. In that case, use the manual method described above.

### Differences in 2D mode 
In 2D mode, the position of the cursor is locked to the current slice. The easiest way to understand is to rotate the view off-axis and adjust the frame in the timeline – watch as the cursor sticks to the data. "Peak cursor" will update the visible slice according to which one contains the peak flux.

Locating sources tends to be a bit easier in 3D because you can see the whole structure of the data all at once, and this also makes masking them (see below) considerably easier. However, 3D mode often requires clipping the display range to avoid the noise obstructing the view. 2D mode has no such issue. In practice, a combination of finding the brighter sources in 3D and then moving to 2D to find the fainter emission gives the best of both worlds.

## Add a mask region
Having found a source, you'd probably like it to go away so it doesn't distract you. You'd also probably like to be able to record its coordinates and maybe even analyse it. Good news, you can ! First we need the "Region setup" panel :
![Region setup](RegionSetup.png)
With the 3D cursor at the correct location, choose a name for your source in the "Name" entry field. Press "Add" to add a cube. Adjust its size using "S" on the keyboard and moving the mouse. Left click to accept the size and right click to cancel. While scaling, you can also press "X", "Y", or "Z" to constrain the scaling to that axis. You can also use "G" to grab the region and move it around, and "R" to rotate it, although you probably don't want to do that.

If you decide you made a terrible mistake and put the region in completely the wrong place, just reposition the 3D cursor. Then press Shift+S and choose "Selection to cursor" from the popup menu to place the region at the new position.

Regions can be selected with the right mouse button with the cursor or or near to them. Press "A" on the keyboard to select or unselect all regions, but note that this selects all other available objects as well. A safer method is to set the numerical entry counter (next to "Name") to zero and use the "(Un)select" button. This will select or unselect all regions with the given naming prefix.

You can toggle how regions are displayed with the "Wire" and "Solid" buttons. The default, "Solid", shows regions as a solid colour (default black : use the colour picker box to change this) whereas "Wire" shows them in outline.

## Analysing a region
With a region selected, press Shift+S and choose "Cursor to selection" to place the cursor at its location. You can then use "Where Am I ?" in the [Navigation panel](../help/analysis-navigation.md) to find its coordinates. But you can also do a lot more within FRELLED that makes this usually unnecessary. Most of these features can be found in the "Region mapping" panel :
![Region Mapping](RegionMapping.png)
Here you can choose from the top drop-down menu various "maps"^1^ to generate : flux maps, contours, isosurfaces, axes, and survey images. The latter are especially useful to examine what's their at other wavelengths. For example, you can load in RGB or individual bands from the SDSS or the Legacy Survey. 

_^1^ Note : "maps" here is used liberally, meaning any kind of object generated which is associated with a region._

The exact features available change depending on which map you've selected. One nice feature is that you can make the maps (adjustably) transparent to overlay them, and even change their brightness and contrast to enhance the visibility of different structures. In most cases, the colour schemes and levels can be changed on the fly, though contours require the map to be regenerated.

**A crucial detail :** if you want to alter an existing map, ensure the region is selected, not the map itself, and set the drop-down map choice to be the map you want to adjust.

When you generate at least one map, you'll see a toggle for its visibility so you can turn them on and off without having to regenerate them.

There are other ways to analyse regions. You can use the "Sum flux" buttons to sum the total enclosed flux, run queries on external databases using the ["Query external databases" panel](../help/analysis-queries.md), or even run a spectral analysis using the ["Spectral analysis" panel](../help/analysis-spectra.md). These are beyond the scope of this introductory guide, but see the links for their help panel information. 

## Exporting
In the "Region setup" panel, the "Export" button will produce three files using your selected regions : two of these contain FRELLED-compatible descriptions so you can load them into other files using "Import" (one uses pixel coordinates, the other world coordinates) and the third is a very basic catalogue file. This contains only the name and spacial/spectral coordinates of each region, but as a very crude way to catalogue your data, it's ten thousand^2^ times easier than doing it with _kvis_.

_^2^ A slight exaggeration. It's actually fifty times faster – it's been measured – but it feels even more._