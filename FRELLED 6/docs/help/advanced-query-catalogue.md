# Catalogue help

This page provides detailed reference information for the "Catalogue" panel of the "Advanced external query" window. Here you can specify which table and/or service to query, which columns to retrieve/display (useful when working with very large databases), and how these are mapped to parameters needed when displaying the results as marker objects.

## Presets

The "Preset" dropdown provides a number of common astronomy databases which are preconfigured for easy use, e.g. RC3 bright galaxies (Messier, NGC, that sort of thing), HIPASS, Gaia etc. After choosing a preset, press "Use preset" to apply its settings. Optionally, you can configure which of its columns to retrieve and display in the "Column configuration" section. 

Note that, especially if you already have an existing table setup, it may take a few seconds to update the settings after pressing "Use preset". Near the bottom of the panel you should see "Query in progress, please wait...". Wait for this to disappear before proceeding.

To use a custom table, select "Custom database" in the preset dropdown. In this case you do NOT need to apply "Use preset".

## Services and finding tables

If using a custom database, select the query service you want to use here, e.g. NED, VizieR etc. If you already know the exact catalogue identifier you want to use, you can enter it directly in the "Table" entry field. 

If you don't know the identifier, use the "Find tables" search field. Here you can enter common names for the survey and this will provide you with a corresponding list of options. If you aren't sure which is the one you want, select it using the radio buttons and use "Catalogue documentation" to check exactly which table your selection corresponds to.

You can only query from one table at a time. When you have selected the one you want, press "Load columns" to load the column headers into memory.

## Column configuration

This section shows a preview of the column headers without having yet retrieved the actual data. The checkboxes on the left govern which columns are actually retrieved and which are used for display in the final HTML tables. For small tables you can simply enable all in both cases; for larger data sets, you may want to be more selective.

Only a short preview of the available columns are shown at any time. Use the "Page" control to move through the full set of available columns. The info buttons on the right provide a bit more information, where available, about what each column represents.

## Column mappings

This section controls how columns in the table are used internally in FRELLED. Of particular importance are the spatial and spectral coordinate columns, as FRELLED requires these when generating marker objects. The mappings are normally set automatically when using a preset table, but must be manually enabled when using custom databases.

Strictly speaking, spectral coordinates are not required for internal marker objects. If missing, FRELLED will place the marker at the central spectral coordinate of the region.

Note that columns required for mapping or filters are retrieved regardless of the settings applied in the "Column configuration" section.

## Other controls

The "Maximum number of rows" and "Maximum file size" entries help prevent downloading unexpectedly gargantuan databases.

The "Query FOV" entry, and its accompanying "FOV units" dropdown, sets how the region size is used for the query. The default "0", regardless of units, means to only retrieve and display results which are found within the spatial boundaries of the region (the spectral limits are governed separately, see the "Conditions" tab for this). A non-zero value means to use a square search field of the specified size at the region centre.

The FOV set here provides a constraint on the filters which can be set in the "Conditions" panel. That is, while you can set up a more complex spatial filter in that panel, it will be limited according to the FOV set in this section.

One exception : if using a FOV of zero when querying without a selected region, a default search box of 3.5' will be performed using the cursor position.