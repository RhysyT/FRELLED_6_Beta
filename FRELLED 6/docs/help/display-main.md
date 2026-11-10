# Main data controls help

This panel sets which FITS file you want to view, whether to use 2D or 3D viewing mode, and controls how the data is converted into a FRELLED-friendly format.

If you're planning a complex project, consider designating a project folder in the "FITS Management" tab. For casual viewing there is no need to do this, and FRELLED will prompt you when this is required anyway.

## FITS files and viewing modes

Here you can set the primary FITS file for display and how to display it. Multi-volume display is possible – see that panel's help file for working with multiple data sets.

Once loaded, data can be viewed either as a 3D volume (default) or in 2D as a series of slices (e.g. channel maps and P-V diagrams). Display mode can be toggled at any time, but different display settings may be needed to optimise their view. See the "Display controls" panel for how to do this.

## Displaying data : getting started

By far the easiest way to load data into FRELLED is to select the FITS file and then press "Load data". This automatically determines (usually) sensible settings for both how to convert and display the data. Afterwards, you can fine-tune the display settings in the "Display controls" panel.

To understand exactly how these settings are determined, it's first helpful to know more about what's going on behind the scenes. See "Displaying data : advanced tips" below for more details, but reading the rest of this help file first is strongly encouraged. 

## Data levels and export range

FRELLED converts the FITS data into a series of (usually) PNG files for display within Blender. Here you can set the data range values for how the data is exported. IMPORTANT : Changing these values requires re-loading the data for this to take effect, and this can be slow !

"Get data levels" finds the requested percentile cuts using the adjacent sliders, defaulting to 50% and 95% of the data values (excluding NaNs and other invalid entries). For example, in a typical observational data set, 50% often represents the baseline value, whereas 95% as the upper limit helps avoid extreme values which might bias the display.

The "Manual data range" sliders set the actual values of the data used for the export. Everything below the lower value will – in 3D – be rendered perfectly transparent and shown at the same minimum colour, while everything above the upper value will be shown at the maximum colour and allowed opacity level (see the "Display controls" panel). You can enter values here manually, or estimate them with the "Get data levels" button.

NOTE : In practice, you actually don't need to worry about this too much, especially if you use the "Load data" button. FRELLED allows you to alter the colour transfer function – that is, how the data is mapped to colours on the screen – interactively, so as long as you use vaguely sensible export values, you can just alter the display afterwards rather than having to fine-tune it at the export stage. The default percentile cuts of 50 and 95 are conservative; most of the time, 0 to 100 will work well.

...BUT the live controls are strictly limited to the exported data range. If you get these wrong, you'll have to reload the data.

So why wouldn't you just always export to the true limits of the data, i.e. 0–100% ? More formally, when the data is exported, data outside the exported range will be given a uniform constant value of the minimum or maximum of the export settings. If the dynamic range of the data is high, this can lead to rounding errors due to the limited numerical precision of the PNG format. Altering the precision in the "Encoding controls" panel in the "FITS Management" tab can help, but setting a sensible export range is usually enough to avoid any problems.

## Loading and previews

The highlighted "Load data" button attempts to do everything for you. In 3D, it sets the export range to be 0.0 (the typical baseline value of observational data) to the true finite maximum of the data, then sets the opacity display range to the 50th and 95th percentile. In 2D it sets the same display settings, but exports over the full range of finite values of the data. 

In principle, if you have no clue WTF is going on, just select a FITS file using the browser, press this button, and all will be well.

BUT NOTE : This overrides any such export and display values you set yourself ! Use "Manual load" to use exact specifications. More details are given in the next section.

To be exact, "Load data" only sets the export range of 0.0–maximum in 3D if a FITS file has a valid sky coordinate system, a median near zero, and a positive maximum value. Otherwise it will use the full finite range of the data.

During loading, the tools will become disabled until the loading is complete. Don't be alarmed if the initial display doesn't show much. Use the controls in the "Display controls" panel to adjust the settings, and only try re-loading data as a last resort.

"Quick preview" is designed for larger data sets where the conversion and loading process may be slow. This will load the data with all your chosen settings, but faster depending on the viewing mode. In 3D it only loads the shortest projection of the data set, while in 2D it only shows the single central slice of the appropriate viewing projection (i.e. a channel map or P-V diagram). See the "Advanced import options" for more details – you'll need to alter these settings afterwards if you want to load the rest of the data.

## Displaying data : advanced tips

When data is loaded into FRELLED, you can toggle between 3D and 2D and see (by default) the same images either volumetrically or as a series of slices (e.g. channel maps and P-V diagrams). The automatic "Load data" settings typically give results which are usable in both 3D and 2D. 

The default behaviour is to produce a single set of images used for both viewing modes. You can change this in the "FITS Management" tab, "Encoding controls" panel with the "Separate 2D/3D images" checkbox. When enabled, both "Load data" and "Manual load" produce independent image sets in each mode ("Load data" produces both automatically, whereas "Manual load" produces only those for the current viewing mode). If only one currently exists, it will still be re-used when switching viewing modes; if both exist, then each mode will display its designated image set.

The other encoding controls are described in that panel's help window. They can help improve the display when the numerical (im)precision of the exported data causes problems, but this is rarely needed.