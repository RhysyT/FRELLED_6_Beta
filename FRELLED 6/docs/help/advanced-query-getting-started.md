# Advanced query overview

This panel provides access to a wider array of databases and complex filters for retrieving objects based on arbitrary scientific parameters. Here you can produce both internal marker objects and HTML files. NOTE : marker object colours and symbols are controlled via the basic query panel options and aren't given their own controls here.

## Basic workflow

The basic approach is to go through each of the three panels sequentially. 

First, set the table or database service you want to query in the "Catalogue" panel. Here you configure which columns you want to retrieve and display, as well as setting how they map to internal parameters. The latter is especially important when importing the results as marker objects.

Next, move on to the "Conditions" tab. This panel lets you configure the more advanced parameter-based filters for the final results (both for marker objects and the generated HTML tables), as well as controlling when objects in close proximity are hidden to ensure a clear display (affects marker objects only).

Finally, a preview of the results is shown in the "Results" tab. Here you can scroll through the table and inspect individual rows. The most important features here are the "Apply to markers" and "Open HTML results" buttons, which load the table as marker objects and open the curated HTML pages (which have much nicer formatting) respectively.

## Worked example 1 : using a preset

Using a preset is the easiest way to get familiar with the query workflow. In the "Catalogue" tab, the "Preset" dropdown comes with a number of services and tables which don't require much further adjustment. Choose one of these (RC3 is a good one to start with) and press "Use preset" to apply it. This will automatically configure the service and table required for the query.

Next, expand "Column configuration" if it's collapsed and check both boxes for "All columns". This will enable retrieval and display of every column in that table. The option to restrict the columns allows reducing very large tables to more manageable sizes, or simply to avoid having to deal with unnecessary information.

For details on setting filters and conditions, see example 3 below. However note in the "Conditions" tab that a default filter is set to only retrieve data from within the spectral range of the selected region. Click "Remove filter" if you want to retrieve objects in the catalogue regardless of their spectral range (the spatial range is generally restricted based on the region size, though this can be overridden with the FOV setting). Press "Update catalogue" here to actually load the table. This may take a few seconds, after which the window will automatically update to show the "Results" tab.

The "Results" tab shows you a quick internal preview of the table, which can be useful for sanity checking the column configuration and filters, when applied. For this example, simply use the "Apply to markers" to show the table inside FRELLED as marker objects, or "Open HTML results" to open the table in a much nicer HTML format. 

## Worked example 2: using an arbitrary catalogue

To find results from specific catalogues, go to "Catalogue" and set "Preset" to "Custom database". Also set the "Service" to "VizieR". Leave the "Table" entry alone, we will set that in the next step.

The easiest way to find a table is to use the provided "Find tables" entry field. Enter "ALFALFA" here and press the corresponding "Find tables" button. Wait for the search to complete and it will then automatically expand the "Browse tables" section. Use the radio buttons on the left to select the table you want to use. In this case, look for "J/ApJ/861/49/table2", "ALFALFA extragalactic HI source catalog; corrected version". Check that this is the correct table with the "Catalogue documentation" button in the section above, which opens the VizieR page for this table. Then press "Load columns" to load the table columns for configuration.

From this point, the procedure is identical to that of example 1 : enable the columns to retrieve in "Column configuration" and then proceed to "Conditions" (see example 3) and finally "Results".

However...

Note that there is another section in "Catalogue" which may need to be manually altered. Expand the "Column mappings" section to specify the crucial columns needed for generating marker objects, in particular the spatial and spectral coordinate columns. 

## Worked example 3: filtering the results

The final feature of the advanced query panel is the ability to filter the table according to different conditions and parameters. This is set in the "Conditions" tab. By default, a simple filter is already configured to ensure that the retrieved data entries are within the spectral range of the region. The basic use of filters is straightforward :

– "Column" specifies the table column to use for the filter

– The condition describes how to apply the filter, e.g. select entries between a range of values or only those above a certain level

– There is also a unit selector dropdown, which can enable basic conversions between different units.

If you only want to apply a single filter, you can stop reading. More complex filters require the use of "Groups". Filters in the default "Group 0" apply to all other groups and sub-groups, and are combined only with an "AND" condition : only objects which satisfy all of the filters will be retrieved.

Adding a group with the "Add group" button in group zero will create different sub-groups at the same level. The basic controls are the same as for group 0, except that these sub-groups are given combination condition toggle buttons : "All", "Any", or "None". "All" is essentially the "AND" condition, "Any" is equivalent to "OR" and "None" is equivalent to "NOT" logic. These apply ONLY to the filters set within each group. With respect to group 0, the sub-groups are ALWAYS combined using AND logic.

The combination conditions apply to all filters within a group. For example, consider the ALFALFA table in example 2 above. In group 1, you could create two filters, say for W50 and MHI, with the "Any" condition. This would then select objects which meet either filter, e.g. only those objects which either have a line width above a given value or HI masses below a certain value. 

Groups can be created within sub-groups (nesting). Parent groups always match to their child groups with their own condition logic. 