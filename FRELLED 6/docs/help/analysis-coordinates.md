# Coordinate configuration

This panel offers controls over the main axes, both in terms of how they're displayed and how they're derived. To that end, it even includes a FITS header keyword editor, so if the axes (or anything else) are found to be seriously problematic, you can probably fix them here.

## Spectral coordinate system and rest frequency

This section sets the rest frequency, or its value in equivalent units, to derive the spectral axis. The first dropdown allows you to select a few common lines and also access the enormous "Splatalogue" database. On the right, the free entry field allows you to manually specify the value together with its units (e.g. "GHz, MHz, kHz" are all understood by astropy).

The second dropdown sets the spectral axis convention :

– "Default" uses the convention specified in the FITS header, if available

– "FREQ" uses frequency. A weird choice, but hey, it's your funeral.

– "Pixels" ignores the world coordinate system and uses simple pixel values. This is normally the case for numerical simulations and provides the ultimate fallback if things go pear-shaped.

For the others, consult any good textbook.

Display controls are also included here. "Hide" simply toggles the display of the axes, while label/line size control the aesthetics. The colour picker controls the colour of the main axes.

## Sky coordinates

Here you can choose whether to use equatorial (J2000) or Galactic coordinates for the sky axes. The default is to use what's specified in the cube, if present. 

Other options are to use angular or physical offset coordinates, i.e. the cube centre is treated as the origin, and coordinates are plotted relative to this (e.g. +/- 1', 2' etc., using units appropriate to the cube size). Selecting physical offsets requires either specifying a distance or using the cube systemic velocity, though the latter only works if the cube centre has a positive redshift.

"Redraw" has special functionality. Its main use is to simply recalculate and redraw the axes after changing the coordinate system. However, it can also be used to optimise the display of the axes. When the axes are first constructed, they are set to be suitable for display in the XY (sky) projection. If you subsequently rotate the view, this button will optimise the axes according to your current viewing angle.

Axes are always derived from the Analysis FITS file. When a different Analysis FITS file is first selected, the existing sky-projection layout is preserved on its initial redraw.

## Editing the FITS header

While the astropy and spectral-cube modules accommodate an enormous amount of variation in the FITS headers, the FITS file standard does not enforce every keyword FRELLED may require in the headers. A header editor is provided here for fixing any cases where keywords are missing or cannot be interpreted.

"Edit FITS header" opens the FITS header used by the Analysis FITS file in an editable table. Click any keyword, value or comment to edit it. Use "Add new" to create a new entry at the end. 

String values use apostrophes and T/F represent logical values (i.e. True or False). COMMENT and HISTORY cards hold their text in "Value".

"Accept" applies the modified header to subsequent analysis operations and closes the editor. Note that this does NOT affect the original FITS file ! Instead it modifies a copy of the header which FRELLED operates on. 

"Revert" restores the header to its file values. "Cancel" does the same but also tells the window to bugger off.

After editing, in the main "Coordinate configuration" panel you can use "Save modifications" to, well, save the modifications. This offers a confirmation choice window where you can decide to overwrite the existing file or save to a new file.

NOTE : Only edits after choosing "Accept" are used in subsequent FRELLED operations, including saving the FITS file (and existing maps and axes are not updated automatically !). The editor here also allows you to do silly things like changing the NAXIS value to something it shouldn't have, but it will prompt you to ensure you don't override protected values by accident.
