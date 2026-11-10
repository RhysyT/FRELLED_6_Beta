# Particle display

As well as volumetric FITS data, you can also display both FITS cubes and tables as particle data. 

- Image cubes : not recommended. Cubes of a few hundred MB can take minutes to load and display at a few FPS. Small cubes are usable, but this mode offers no real advantages over conventional volumetric display.

- Particle data tables : normally these will load at a very high performance level (few hundred MB of tens of millions of particles takes seconds to load and displays at a high FPS). Data must have x, y, z as the first three columns. Options for viewing additional columns are described below.

For tables, supported formats are whitespace-separated ASCII, comma separated, and FITS. Lines commented with a # are ignored. Note that FITS tables generally load much faster than ASCII files, and exact performance is strongly system and data-dependent.

When adding particles in this panel, you have the option to display them as vectors, provided the columns are of the format x, y, z, dx, dy, dz (e.g. velocities or other directional component). Vectors can also be added as a map type associated with specific regions : for this method, see the "Region mapping" panel help file.

## Components

To add a particle data set, use the green "+" button or go straight to "Choose source file" to select the data table.

The container shows the name of the component, with the left radio button (default ON : small filled circle) toggling visibility. The right radio button (default OFF : small open circle) toggles vector display. Click the component name to change it.

You can remove components with the green "-" button. You can also reload the component from the source file using the refresh button (circular arrows) if it changes externally.

## Appearance

Below the component container is a second sub-panel where you can control the particle appearance :

- N-body / SPH : Choose between showing the particles as small sharp-edged points or give them some diffuse size. Both have adjustable transparency.

- GPU / native : Choose between a rendering method based on the GPU rendering capabilities or the native Blender point cloud display. SPH particles must use the GPU method. For n-bodies, there isn't much practical difference between the two except that the native method shows the particles as squares rather than circles.

Opacity, colour, and size : These can all be controlled using fixed values or by specifying a column in the table using the drop-down menu. If using columns, the numerical values act as multipliers. Opacity and colour can use logarithmic transfer functions via the checkbox; default is to use a linear scale. Setting "Colour" to use a column changes its colour picker to a drop-down menu to select a colour scheme.

IMPORTANT : Pay particular attention to "Size" ! Large numbers of transparent particles which overlap along the line of sight require significant GPU resources and can greatly reduce the frame rate in the 3D viewport. If the display seems slow, try reducing the size value or multiplier. 

Note that FRELLED is semi-smart about choosing a size value, and will look for recognised column labels (SmoothingKernel, SmoothingLength, KernelSize) to automatically determine the size column. If none are found, it defaults to the fourth column when there are only four columns, or the "Custom" value as a final fallback. 

Related to the above issue, the "High precision" toggle at the top of the panel (disabled by default) sets the display to use a floating-point rather than an 8-bit buffer. In most cases this makes only a small difference, but for large numbers of low opacity halos, this can significantly brighten their appearance. It incurs a generally small performance penalty, but as with size, disabling this can help when the display seems sluggish. 

## Vector display

Generally self-explanatory. Set particles to display as vectors using the right-hand radio button in the component container. This requires their first six columns to be x, y, z, dx, dy, dz. When enabled, you can set the line and arrow colours using the colour pickers, as well as controlling the line length, line thickness, and arrow size using the numerical sliders.

## Even more display options !

You can control the colour transfer function used for particles much as you can for FITS volumes. To do this, activate "Enable display controls" in the particles panel. This will link the "Display controls" options to the currently-active particle component (overriding the link to the FITS volume, if present). You can then set the opacity and colour minimum and maximum values much as you would for volumetric data (see the panel's help file). 

Activating this option will initially set the ranges to the true (finite) minimum and maximum of the particle data. This can be problematic if a few particles have really extreme values. To get around this, you can use "Get data levels" in the "Main data controls" panel to find specified percentile ranges (see that panel's help file). This will set those values in the "Manual data range" sliders : copy and paste those values into the display controls section to see the results. 

When applied to particle data, "Get data levels" operates only on the current frame. This will use the opacity column if one is selected, otherwise the colour column, with a fallback on the fourth column if neither are specified. It will revert to using the FITS volume only if all particle components are hidden, or none are loaded.

## Animation

The opacity, size, and colour values can all be animated using the dedicated GUI controls found in the Figures tab "Animate ALL THE THINGS!" panel. However particles can also have their positions animated using their source files, either using a single file or by providing a sequence of files with each one containing data for one simulation frame.

- Single file mode : This option (default) will check the file metadata in its header for keywords containing the number of particles : NPARTICLES, N_PARTICLES, NPART, or NUM_PARTICLES (case-independent). It then assumes that the first, say, 1,000 rows give the particle data for the first frame, the next 1,000 rows are the second frame, and so on. The "start frame" sets which Blender frame the first set of particles are assigned to (it does not skip rows in the particle file itself).

If no particle number keyword is found, you can set the value manually, but expect strange results if you get this wrong. Adjusting the end frame allows you to limit the animation, with subsequent frames in Blender using the last frame of the particle data. This mode requires the same number of particles per frame.

If neither metadata nor a particle count is supplied, the whole table is displayed as one static frame.

- Sequence file mode : This mode lets you use a sequence of files named e.g. MyParticles_00N.txt (does not have to be zero-filled). Particle numbers do not have to be identical between frames. When the Blender frame is set to a value outside the particle data range, it will use either the start or end frame particle values. If a frame is missing from the sequence, the preceding frame will be shown with a warning.

Both modes update the real time display in the 3D viewport. Use Blender's timeline along the bottom of the screen to set which frame to display, and the frame and playback controls to play the animation.

Note also the "Track" toggle button at the bottom of the panel. This sets the 3D viewport target (the "pivot" point around which the view rotates) to be the median particle position, updated each frame. It also alters the viewport initial field of view to enclose ~90% of the particles. When this is enabled, you can still alter the zoom level and rotate around the particle centre, but you cannot translate (pan) the view. If you have a single region selected with a camera, this will also change the viewing target of the camera.

## Practical notes

FRELLED is primarily designed for working with FITS volumes, and there are some limitations when working with particle data. Most importantly, particles and FITS volumes can be overlaid, but particles are not correctly occluded by the volumetric data.

Loading in a particle component does not alter or generate any axes, or set a world coordinate system for the "Navigation" panel to use. Likewise, particles cannot be used for generating any maps (except vectors), surfaces, or for spectral analysis; region clipping to limit the particle display is also not supported. Their appearance is, however, adjustable with the "Spectral stretch" slider in the "Advanced display controls" panel. 

Particle data remains external to Blender. This keeps the .blend files relatively small, but means reloading the particle data each time the file is opened.
