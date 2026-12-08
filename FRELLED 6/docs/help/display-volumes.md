# Multi-volume display help

FRELLED can combine separate FITS files in two main ways :

1) You can have one FITS file control the opacity and one control the colour

2) You can overlay an arbitrary number of different FITS files as fully independent volumes. 

Performance of the latter option is system dependent, but there is no intrinsic limit on how many cubes can be loaded or how large they can be. However, all cubes must have exactly the same dimensions and have the same world coordinate system – FRELLED checks dimensions, but does not align or resample the data. 

IMPORTANT : Overlaying volumes requires Blender's built-in "Eevee" rendering system, rather than the custom-written "Direct GPU" engine which FRELLED uses by default. Switching back and forth is easy though : just use the dropdown in this panel.

## Adding and managing volumes

This section shows which files have been loaded into FRELLED. By default, this will show the single FITS file loaded from the "Main data controls" panel, if loaded. Select a new FITS file to overlay using the file browser icon (or the "+" button) and press "Load selected file". The list will then update. Use the small eye symbol in the list to toggle their display on and off. The "-" button removes a selected volume from the FRELLED display.

The order of the files can be controlled using the up and down arrows. Ordering affects which file has priority in the display, with the uppermost file having priority. Increasing the opacity of this file will thus obscure the others in the list. Changing the order will change how FRELLED displays the files, which requires some backend jiggery-pokery that may take (typically) seconds to tens of seconds to update.

NOTE : Ordering is only important in multi-volume mode and doesn't affect multi-component mode. It generally only has a weak effect on the actual visible result. A file displayed using low opacity can still be visually overwhelmed by a file set to display using high opacity which is given a low ordering priority, so for fine-tuning the display, the regular display settings are usually more useful than adjusting the order.

The rest of the FRELLED controls (i.e. the "Display controls" and "Advanced display controls" panels) relate to whichever file is currently highlighted in the list in this panel. Exactly how these settings apply depends on which mode is used.

## Multi-volume and multi-component modes

Multi-component mode : Available in 3D mode only, this is limited to two files (adding another will instead update the secondary file). The first sets the opacity of the data while the second sets the colour. This is particularly useful for simulations where different physical components are readily available. For example, you could use density to set the opacity and temperature to set the colour.

In this mode, the role of each file is determined by the order in which they were loaded, NOT the order they're shown in the panel. Thus the first file ALWAYS controls opacity and only opacity. While you can control the display properties (data range, brightness and contrast) for each file, you cannot alter which one affects opacity and which affects colour. However, hiding the secondary file will have the display use the primary file for the colours, effectively restoring the usual single-volume mode.

Multi-volume mode : Here you can overlay as many files as your system allows. Each file allows for full independent control of its opacity and colour. All the controls function as in the case of using a single file, except now there can be more of them, and velocity maps don't work. 

This mode is available for both 3D and 2D viewing. 2D multi-volume mode disables the possibility of using heightfields (because that would be confusing and weird). As with single-volume display, 3D and 2D modes remember different opacity and displayed data range levels, so setting the maximum data level in 3D mode does not affect the 2D display. You can also toggle between 3D and 2D mode and the appropriate settings are retained.

If you need to reload a volume with new export settings, use "Reload selected".

## Blink mode and Direct GPU limitations

Note that if you're using the "Direct GPU" rendering engine instead of Eevee (see the "Encoding and controls" panel, but you can also select this here), this can currently only show one volume at a time. In this case, the visibility controls set which of the loaded volumes is shown. You can also activate this same "Blink mode" when Eevee is selected, as blinking between volumes can be a useful way to compare different cubes.
