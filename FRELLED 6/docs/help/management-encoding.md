# Encoding and performance controls

This panel lets you control the numerical precision at which FRELLED encodes the output image sets. It also allows you to adjust settings which can substantially improve performance. If you're experiencing a laggy display, this should be the first place to check.

## Encoding controls

These can normally be left alone, but under certain conditions, adjustments can be helpful. FRELLED attempts to warn you of this – see "Hidden figures" below – so you don't need to be too pro-actively concerned about choosing the right encoding level.

The basic limitation is the dynamical range of the data. Whereas the original FITS cubes contain the full range of data values at their encoded precision levels, when exported into PNG, this precision can be reduced. This can become visible when, for example, exporting the full range of the data but trying to display only a much more limited range.

For example, suppose you export values from 0 to 1,000,000 using “Linear” encoding and 16-bit PNG. This gives 65,536 possible levels, spaced about 15.3 data units apart. Faint values such as 1 and 2 both round to zero, so adjusting the display afterwards cannot distinguish them. Exporting a narrower range of 0–100 reduces the spacing to about 0.0015 data units, allowing those faint values to remain distinct.

## Available encoding formats

The default 16-bit precision PNG files can be changed in the drop-down menu to either 8-bit PNG, 32-bit float TIFF, or 32-bit float EXR. Lower precision files can consume less disk space and GPU memory (VRAM), in principle allowing for higher performance and/or the display of larger FITS files. In practice, the performance bottleneck tends to be other display characteristics of Blender, e.g. the number of image planes along the line of sight, but reducing precision might help in some cases.

Higher precision files allow for greater dynamical range, i.e. displaying data over narrower data ranges while maintaining the same exported range. They will also use more disk space and can require more VRAM, so it's usually worth trying to change the exported data range before resorting to higher precision data.

## Other encoding and related options

A few other options are also included :

- Half-precision textures : This updates live, reducing the encoding precision when loading into the GPU but without altering the original image set.

- Separate 2D/3D images : When unchecked (default), the same image set used in either viewing mode is used for the other. When enabled, generating images (either with "Load data" or "Manual load", both in the "Main data controls" panel of the "FITS Display" tab) generates different sequences for each mode. "Load data" automatically generates both 2D and 3D images, whereas "Manual load" only generates the image set for the current viewing mode. Switching from one to the other will use the appropriate image set if available, otherwise reusing whichever image set exists if only one has been generated.

- Linear/logarithmic : Sets the space in which the data is encoded. The default is logarithmic as this is better for preserving the lowest data values in data of high dynamic range, with a relatively small penalty for the accuracy of the higher data values. Linear gives better results at the higher end but loses precision for the lower values. When covering negative values, logarithmic data is shifted to be positive (adding a small constant if the minimum exported value is zero). This means that logarithmic encoding by itself is not guaranteed to preserve precision, since e.g. the difference between 0.1 and 0.2 is not the same as the difference between log(100.1) and log(100.2).

- Rebuild textures : This will regenerate (or reload if they already exist) the image sets using the specified file format and encoding options, automatically updating the display when complete. This uses the current export settings, and as with the other conversion operations, this can take some time to complete. "Manual load" and "Quick preview" also respect the encoding settings here; "Load data" chooses linear/logarithmic for itself, but still uses the specified file format and encoding precision.

- Inspect textures : This shows a simple estimate of how much memory the currently-loaded image sets consume, including those not actually visible, both for the GPU and on disk.

## Hidden figures

FRELLED attempts to estimate whether the selected precision level is sufficient to display the data as requested. 

When you use “Load data”, FRELLED checks whether the proposed encoding preserves distinctions across two representative ranges: specifically, the 5th–95th percentile and the initial opacity range (50th–95th percentile), limited to the export range. It accounts for the image format, texture precision and conversion used for display.

If either range collapses to a single displayed level, a warning offers “Proceed” or “Cancel”. Choose “Proceed” to continue with the proposed settings, or “Cancel” to adjust your settings before trying again. With “Separate 2D/3D images” enabled, both proposed image sets are checked.

This procedure detects only severe precision loss, and a warning-free load can still lose finer distinctions. The check runs for “Load data”, but not for manual loading, rebuilding textures or changing texture precision live (i.e. by enabling half precision).

## Performance controls

Two options here have substantial effects of the real time performance, at the cost of the displayed image quality.

- Renderer : Here you can select the engine used for converting the on-disk data to what's shown on the screen. The default, Eevee, is the one written by the Blender developers and is tremendously powerful. The second, "Direct GPU", is custom-written for FRELLED. It's optimised for the display of transparent image planes and can significantly boost the frames per second in the real time display. The penalty is that it can have more occlusion artifacts. For example, a mask region may not fully mask the data it contains, or you may see it incorrectly hidden by the FITS data, and the 3D cursor may be over-obscured. Nevertheless, the performance boost can make this a preferred option.


Note that when using Direct GPU, true multi-volume display is not currently supported. The visibility controls in the multi-volume control panel will instead only permit one volume to be visible at any time. Additionally, any options that require the use of Eevee, or would risk an incorrect display, raise a prompt to the use to choose how to proceed (i.e. using Direct GPU if possible, switching to Eeevee, or cancelling the operation).

  
- Viewport pixel size : This sets the real time resolution scaling of rendered viewport previews. A setting of 1 means to show them at their original pixel size. Larger values degrade the resolution, which can give a significant performance boost at the cost of image quality. A value of 2 is usually fine; values of 4 and above start to become noticably bleurghk but this may be useful for displaying very large data sets.
