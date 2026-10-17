# FITS operations help

This panel lets you do a couple of very basic operations to process the Analysis FITS file. Both of these account for any edits made to the FITS header via the editor in the "Coordinate configuration" panel

## Mask FITS

This button creates a single new FITS file, with the voxels in every selected region (accounting for mesh geometry) set to NaN. That's it.

## Make FITS

This button creates one FITS file per selected region, using the region name to set the file name, with its world coordinates adjusted appropriately. The exported FITS files are produced using the rectangular bounding box for each region. If a naming conflict is detected, FRELLED will prompt you to confirm replacement or cancel. 
