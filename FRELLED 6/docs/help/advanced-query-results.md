# Results help

This panel shows a preview of the query in a simplified tabular form. This gives you instant access to the results of the query, which is useful in itself but also as a sanity check that the query has run as intended. You can also use this page to access the more sophisticated HTML version of the table, and load the results as marker objects inside FRELLED directly.

## Table preview

Here you can see a small preview of the table. A drop-down menu lets you choose whether to sort by a particular column or (default) use the table's native sorting. Since most tables tend to be large, only a small part can be shown here. Use the two page controls to advance by row and column. This is only intended as a preview, and for a more detailed inspection, see the HTML files described below.

## Marker objects

"Apply to markers" creates catalogue marker objects from the selected result and any checked results belonging to the selected regions. If no region is selected, it uses the selected result's parent region. These are associated with their parent region, so deleting the region will also delete the markers. New marker groups use the settings in the main query panel (in the "FITS Analysis" tab) for their symbol type, size, colours, and text settings.

Markers from other results are retained. Applying the same cached result again updates its marker group and preserves that group's display settings. This means you can create one group of markers using one set of settings, then load markers from another table with different display settings.

The number of marker objects has an internal safety limit which can be set in the "FITS Management" tab's "Safety limits" panel. Blender gets very angry if the number of objects gets too high... in practice, a few thousand objects should be fine, but a few tens of thousands may start giving you grief.

## HTML files

"Open HTML results" displays the full filtered table in the browser. This is a much nicer way to display the results, including a search feature, sorting options, pagination control, and the options to save the table in CSV and other formats. It also provides links to the original database, documentation, and individual links to each entry as it occurs in the source database. Oh, and it even shows you the corresponding ADQL query, if that's your sort of thing.

The HTML tables default to using the same celestial and spectral coordinates as set in FRELLED's "Coordinate configuration" panel, but you can change these on the fly in the HTML tables themselves.
