# Analysis files

FRELLED can display one file while analysing another. This is useful when a file may need reprocessing to optimise its display but which invalidates its original flux values. In this panel you can choose which file to use for analysis, independently of the display file.

Choosing a display file automatically sets the file to use for analysis, but choosing an analysis file does not change the display file. Unlike the display file, no explicit loading is required here. The analysis file specified is instead loaded into memory only when it's needed.

The analysis file is used in almost all tasks in the "Analysis" tab. The major exception is the "Peak cursor" button in the "Navigation" panel, which still uses the display file. It should ordinarily have the same pixel dimensions and world coordinate system as the display file though, otherwise things can get messy.

## Project folder

Each project has a folder containing its saved Blender viewer, generated assets and analysis outputs. Use "Define folder" to choose a folder outside the FRELLED installation. You can also choose the FITS file directory. Loading display data without a chosen folder creates a disposable project in the testing area. Analysis operations that need a folder will prompt if none has been set.

"Assets" contains generated images and catalogue tables needed by the project. "Regions" contains region exports and operation histories. "Mbspect" contains spectral outputs. Keep these folders together with the Blender viewer when copying or moving a project. Original FITS files remain at their selected locations.

"Save" updates the current viewer and its project. "Save As" in a folder outside the current project copies its assets, region files and spectral outputs into that folder. The original project is retained. A second viewer saved within the same project shares its assets. "Save Copy" creates the saved copy while keeping the original project open.

Changing "Project folder" copies the loaded viewer's required assets to the chosen folder and directs future outputs there. Earlier analysis products remain in their previous folder. To copy the complete set of managed project files, use "Save As" in a different project folder.

The shared export index only records where reusable images can be found. Deleting this index does not remove project images. Deleting a project removes its saved viewers, assets and results. Keep wanted projects outside the disposable testing area, and close Blender and its jobs before clearing that area.
