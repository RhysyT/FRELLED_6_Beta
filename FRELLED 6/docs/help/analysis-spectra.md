# Spectral analysis help

This panel provides access to a Python implementation of the MIRIAD task "mbspect". This spectral analysis task is quite involved. Full documentation is available online  :
https://www.atnf.csiro.au/computing/software/miriad/doc/mbspect.html

This file provides only the key differences between this version and the original MIRIAD implementation.

## Spectral FITS file and plot window

PLACEHOLDER: independent FITS chooser, defaults copied from "Files", world-coordinate transfer from the displayed cube, widths in spectral-cube pixels, and use of other panels while the plot remains open.

## Differences with MIRIAD

This version runs directly on the FITS file with no MIRIAD file required or produced at any point.

The original "mbspect" would often fail with position fitting with unhelpful error messages, or worse, fail with no error at all, or worst of all, give a spectacularly bad fit and no warnings. Extra protection is included here to prevent this. When the "Posfit" checkbox is enabled, set the pixel tolerance for an acceptable fit in the accompanying entry field.

Various automatic settings are included that were not available in the original mbspect, most of which are enabled by default. For example, the spectral range ("x-range" to maintain the mbspect convention) can be set to be symmetrical about the region's spectral centre (i.e. the object's systemic velocity) without having to specify the exact start and end values. Similarly, regions with overlapping sky footprints can be used to automatically mask the corresponding parts of each other's spectra for more accurate baseline fitting.

One new parameter is added that was not available for mbspect : "Pre-Hanning". This is like pre-drinks, but less fun. Provide here the level of Hanning smoothing (the kernel width) applied directly to the FITS files in order to get an accurate calculation of the integrated S/N, shown in the resulting graphical spectra. Note that this is NOT the same as the regular "Hanning" parameter, which is applied by this query to the spectra and does not affect the FITS data itself. 

## Running the query

Generally the best option is to use "Full". This produces a file containing the input parameters (which can be directly used in the original mbspect if desired), the measured output parameters, and the spectrum. 

"Quick" will still write the output parameters to the console, but produces a file containing only the mbspect input parameters. This is essentially obsolete and mainly only useful for testing.

Both queries have the option of producing a graphical output using matplotlib instead of the archaic PGPLOT. Unlike mbspect, the spectra produced also contain key diagnostic parameters such as total flux, peak and integrated S/N, and the positional separation from the input coordinates. Once run, you can check the saved results with "Open results folder". 

If position fitting was enabled, you can compare the fitted with the initial position (i.e the region coordinates) with "Cursor to fit", which places the 3D cursor at the fitted position. Alternatively, "Move to fit" moves the region itself to the fitted position.
