# Query external databases help

This panel lets you query external databases, producing HTML files of known objects in selected regions, opening images from available survey databases, and importing marker objects directly into FRELLED. For loading survey images directly into the 3D viewport, see the "Region mapping" panel.

Queries which open browser results, including images, will work with no region selected using the cursor position instead (with a default field of view of 3.5', because why not). Marker object queries require at least one selected region.

## Query types

Four checkboxes specify what type of query to run :

– NED / SIMBAD : Opens NED/SIMBAD browser results for each region. When an index page is needed, an HTML file links to these results. Further details of how these queries are generated are given below.

– Images : Produce an HTML page for each selected region giving access to various survey images. This opens a dropdown "Choose images" to select which survey to use, which includes SDSS, the DESI Legacy Survey, GALEX, Pan-STARRS, DSS2, and 2MASS. You can also configure a custom survey if you can figure out how this works. Good luck !

– Objects : Import objects found within the selected regions via NED and/or SIMBAD queries. This opens a dropdown to specify which survey to use as well as options to set the display of the marker objects. Repeating queries add to, rather than erasing, existing markers, hence you can accumulate the results of many queries here. It also opens two checkboxes which allow you to exclude objects whose primary name begins with "SDSS" or "WISE", as these can be numerous and tend to crowd the field.

The maximum number of marker objects has an internal, adjustable safety limit found in the "FITS Management" tab in the "Safety limits" panel. Blender can be unhappy when the number of objects in a scene exceeds (typically) a few thousand, so this prevents things from going nuts.

## Other query details

If NED is enabled, you can choose between the "Classic" and "Modern" NED interfaces. However the Classic interface is extremely flaky and unreliable, so unfortunately this is best avoided.

"Specify objects" allows you to limit the query results (excluding image queries) to specific objects. This opens a pop-up window where you can choose from the various object types recognised by NED and SIMBAD. Unfortunately this option is non-functional for the modern NED interface, though it does apply to marker objects.

"Redshifts" restricts the query results to objects which have available redshift measurements. You can further restrict this to objects which fall within the spectral range of each region with "Range", which is automatically enabled when "Redshifts" is checked.

"FOV" lets you specify the field of view of each query in the units given in the dropdown. Use the default zero to use the field of view corresponding to the region size. 

## Running queries

PLACEHOLDER: enabling "Objects" also enables "Redshifts", which can be turned off afterwards. Basic marker queries retain available results when a catalogue service fails, with a short panel warning and details in the console.

Choose "Basic query" to run the query with the parameters specified here. Or, if you need more options, use "Advanced query" to set up more complex queries with e.g. VizieR and other services. Advanced queries use the FOV and marker display settings from the basic query panel. Builder queries of the main NED and SIMBAD object tables also use its object-type, redshift and survey-name exclusion filters. Other advanced catalogue queries have their own filters.

Note that browser queries using the "Modern" NED interface are limited to a 1 degree enclosing radius. The "Classic" interface allows 5 degrees. NED marker imports use a separate table query and can cover larger fields. Use SIMBAD for a larger browser query here, or use NED (or another service) via the "Advanced query" window instead.

Finally, several mirrors are available in the event of server downtime. FRELLED tries enabled image and VizieR catalogue sources as needed. You can adjust these using the "FITS Management" tab's "Survey mirrors" panel. SIMBAD has its own automatic mirror selection. NED uses its original service.

