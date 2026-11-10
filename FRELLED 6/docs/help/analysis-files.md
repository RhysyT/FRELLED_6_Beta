# Analysis files

FRELLED can display one file while analysing another. This is useful when a file may need reprocessing to optimise its display but which invalidates its original flux values. In this panel you can choose which file to use for analysis, independently of the display file.

Choosing a display file automatically sets the file to use for analysis, but choosing an analysis file does not change the display file. Unlike the display file, no explicit loading is required here. The analysis file specified is instead loaded into memory only when it's needed.

The analysis file is used in almost all tasks in the "Analysis" tab. The major exception is the "Peak cursor" button in the "Navigation" panel, which still uses the display file. It should ordinarily have the same pixel dimensions and world coordinate system as the display file though, otherwise things can get messy.

## A note on project folders

Many analysis tasks in FRELLED can be done on the fly. Others require external data, which must be stored somewhere. When FRELLED needs this, it will automatically prompt you to designate a project folder where these will be stored. 

You can also pre-empt this using the "Project management" panel in the "FITS Management tab" (see that panel's help file for more information). Doing this ahead of time has the advantage of automatically saving many settings used when generating the various maps (e.g. moment 0, renzograms, etc.) available in the "Region mapping" panel. Without this, you can still generate many components, but you won't be able to retrieve the exact settings used to generate them later on.
