# Main data controls help

This panel sets which FITS file you want to view, whether to use 2D or 3D viewing mode, and controls how the data is converted into a FRELLED-friendly format.

## FITS files and viewing modes

Here you can set the primary FITS file for display and how to display it. Multi-volume display is possible; see that panel's help file for working with multiple data sets.

Once loaded, data can be viewed either as a 3D volume (default) or in 2D as a series of slices (e.g. channel maps and P-V diagrams). Display mode can be toggled at any time, but different display settings may be needed to optimise their view. See the "Display controls" panel for how to do this.

## Data levels and export range

FRELLED converts the FITS data into a series of PNG files for display within Blender. Here you can set the data range values for how the data is exported. IMPORTANT : Changing these values requires re-loading the data for this to take affect, and this can be slow !

"Get data levels" finds the requested percentile cuts using the adjacent sliders, defaulting to 50% and 95% of the data values (excluding NaNs and other invalid entries). For example, in a typical observational data set, 50% often represents the baseline value, whereas 95% as the upper limit helps avoid extreme values which might bias the display.

The "Export data range" sliders set the actual values of the data used for the export. Everything below the lower value will – in 3D – be rendered perfectly transparent and shown at the same minimum colour, while everything above the upper value will be show at the maximum colour and allowed opacity level (see the "Display controls" panel). You can enter values here manually, or estimate them with the "Get data levels" button.

NOTE : In practice, you actually don't need to worry about this too much. FRELLED allows you to alter the colour transfer function – that is, how the data is mapped to colours on the screen – interactively, so as long as you use vaguely sensible export values, you can just alter the display afterwards rather than having to fine-tune it at the export stage. The default percentile cuts of 50 and 95 are conservative; most of the time, 0 to 100 will work well.
...BUT the live controls are strictly limited to the exported data range. If you get these wrong, you'll have to reload the data.

## Loading and previews

The highlighted "Load data" button does the actual export and loads the data for display into FRELLED. During loading, the tools will become disabled until the loading is complete. Don't be alarmed if the intial display doesn't show much. Use the controls in the "Display" panel to adjust the settings, and only try re-loading data as a last resort.

This section also includes "Auto import", which can be used if you still have no idea WTF is going on. In that case, just select a FITS file using the browser, press this button, and all will be well. More precisely, it will load the cube using the default settings, overriding any alterations you might have made.

"Quick preview" is designed for larger data sets where the conversion and loading process may be slow. This will load the data with all your chosen settings, but only for the shortest projection of the data set. See the "Advanced import settings" for more details – you will need to alter these settings afterwards if you want to load the rest of the data.
