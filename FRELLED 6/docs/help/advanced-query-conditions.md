# Conditions help

In this panel you can set more advanced options for data display. Filters can be set based on exact data values, limits, ranges, or whether an object has a measured value at all. Conditional logic for how filters are combined can use AND, OR, and NOT. Filters can be grouped and nested to enable complex selection criteria, if that's your sort of thing.

## Filters

Filters are always arranged in groups, but the simplest case will just use a single group (group 0) and a single filter. Many queries are given a pre-generated filter which restricts the results to the spectral range of the region, so (especially if using a preset) don't be surprised to already see a filter set up here.

Filters can affect not just the resulting display of the data, but also whether it's initially retrieved at all. Choose from the dropdown underneath "Add filter" to select whether to limit the data at the point of the query ("Before download") or only applied to the results afterwards ("After download", selected by default for new filters). This can be important when managing very large queries. For smaller data sets, "After download" is preferred because you can then alter the filters without having to download the catalogue again. See also "Groups" for how this is applied when using filter groups.

The settings available for each filter depend on its settings. All filters require choosing a column from the dropdown menu, followed by a setting for how to apply it (e.g. "Between", "At most", "Known"). This will then alter the available options shown. For example, "Between" requires the user to specify values of both the lower and upper limits, whereas "Known" has no further settings : this simply requires a value to be present in that column for each object which will be shown.

Filters can apply to strings and lists as well as numerical parameters. Selecting an "In list" filter allows you to enter lists of values (typically as comma-separated lists) for matching. For example entering either "1,3,7" or "[1,3,7]" selects rows whose chosen column equals 1, 3 or 7. You could also enter, say, ["E","S0","Sa"] to match galaxy morphologies using those string parameters.

While "In list" matches the whole string with any of the specified values, "Contains text" or "Starts with" take one search string per filter, which can potentially match with many different rows. For example "Starts with" using the value "NGC" would find every row in a column where the entry begins "NGC", i.e. finding all objects with an NGC ID.

## Conditions

As well as setting how filters are applied, the conditional logic used when dealing with multiple filters can also be changed. Groups are explained in more detail below, but in the default global group 0, the only possible logic is AND. That means that if you create multiple filters in group 0, the results must satisfy the criteria given by all filters in this group.

Sub-groups allow other types of logic : "All" (meaning AND), "Any" (meaning OR) and "None" (i.e. NOT). These apply to all the filters set in that group and also with respect to its child group, if present. 

## Groups

Group 0, the global group, has a couple of special properties. Each filter here has a different setting for when it's applied, i.e. before or after download, whereas in all other groups, only one such setting is possible for the whole group. Group 0 also only allows joining filters with "AND" logic, whereas other groups can use different conditional logic (see "Conditions" above).

Groups can both be nested within each other and exist in parallel. 

As an example for the parallel case, suppose in group 0 you create two groups. The first group has the "Any" condition, and has one filter that selects galaxies that are greater than a specified line width and another which selects those above a certain stellar mass. The second group might have a filter to select galaxies which have NGC in their name. The result of this will be to return only NGC objects but which meet either the line width or stellar mass criteria.

For the nested case, the parent group condition (Any/All/None) applies to how it matches the results from its child group(s). For example, you could create group 1 to have no filters of its own but use the "Any" condition. Inside this you could create group 2, with an "All" condition and two filters, one for objects exceeding a certain line width and another for exceeding a given mass. A third group, also nested within group 1 (thus parallel to group 2) could have the "All" condition and filters to find galaxies below a certain line width and below a given mass. 

The result of this would be to return objects which are EITHER above both a certain width and mass OR below separate width and mass thresholds, in effect allowing you to select extreme objects at opposite ends of the spectrum. 


## Hiding close object markers

Sometimes catalogues can include multiple objects in very close proximity to each other. This can result in a very confusing display when using marker objects. This section provides the option to suppress some of the objects to prevent them crowding the view.

When enabled, set the angular and velocity difference for the matching. Each object is checked for others within those ranges (though the behaviour is adaptive depending on whether an object actually has a measured velocity or not). If any are found, the preference is to hide those which are not in the specified list of major identifiers. For example, the galaxy NGC 1234 is probably more important than SDSSJ123456+blah. If there are no major objects, then the preference is given to the object which has a redshift measurement (as these are usually brighter than those without). A fallback is to pick one at random.


## Downloading and expert queries

For even more control over the queries, use the ADQL controls at the top of the panel. When enabled with the checkbox, this overrides some of the GUI settings ("after download" filters are still applied). Use "Edit ADQL" to open a Blender text editor where you can enter an ADQL query. Full instructions on using ADQL can be found here :

– https://www.ivoa.net/documents/ADQL/

With example queries available here :

– https://dp0-2.lsst.io/data-access-analysis-tools/adql-recipes.html

Once you have your query set up, use "Update catalogue" to run the query. If you disable the ADQL, your query will be retained for later use.