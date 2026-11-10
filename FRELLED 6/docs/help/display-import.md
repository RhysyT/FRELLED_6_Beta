# Advanced import options help

The controls here are mainly useful for importing large data sets. "Large" here is system-dependent, but typically means > 1500 pixels on a side. Smaller data sets do not usually benefit from adjusting these settings.

## Export and import projections

FRELLED works by converting the supplied FITS data set into a sequence of image files (typically PNGs). One set of PNGs is provided for each major projection, typically the sky view (where each PNG corresponds to a spectral channel) and the RA-Vel/Dec-Vel position-velocity diagrams. The buttons here control which projections are exported to PNG and which are then imported into FRELLED.

A typical use case is to disable both the export and import for one or two projections. FRELLED will still load the data for the remaining projection(s) and optimise its view accordingly (though you may need to rotate the view to see the full data), and this can significantly reduce memory usage and loading time.

You do not normally need to disable the export if reloading a file. FRELLED uses a centralised cache from which existing images will be re-used if already exported with the same specified settings.

## Sparse sampling

By default, FRELLED loads every image in every projection. However, it also has the option to only load (meaning both export and import) every nth image. The options for this slider are :
– 0 : Import every slice.

– 1 : Adapt the stride factor such that the number of slices in each projection will be approximately equal.

– >1 : Multiply the stride factor for all projections by the amount calculated in the case of a sparse factor equal to one.


In typical use, a value of one usually gives good results for large asymmetric cubes (e.g. data sets with larger spatial sizes than the number of channels). Higher values are normally only required for very large data cubes.