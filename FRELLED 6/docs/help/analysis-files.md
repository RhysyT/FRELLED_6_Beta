# Analysis files

FRELLED can display one file while analysing another. This is useful when a file may need reprocessing to optimise its display but which invalidates its original flux values. In this panel you can choose which file to use for analysis, independently of the display file.

Choosing a display file automatically sets the file to use for analysis, but choosing an analysis file does not change the display file. Unlike the display file, no explicit loading is required here. The analysis file specified is instead loaded into memory only when it's needed.

The analysis file is used in almost all tasks in the "Analysis" tab. The major exception is the "Peak cursor" button in the "Navigation" panel, which still uses the display file. It should ordinarily have the same pixel dimensions and world coordinate system as the display file though, otherwise things can get messy.

## Project folder

Running queries on external databases, summing the flux, and performing spectral analysis tasks in FRELLED all save external files for later use. These require a project folder to save them and ensure they don't all get mangled up in an ungodly fashion. Operations that require such a folder will automatically prompt to set its location, but you can also set this manually here at any point. You can either specify the location directly or choose to use the FITS file directory as the parent folder.

When you save a FRELLED file, the project folder is stored. Changing the folder only changes where future outputs are stored, with existing products staying where they are.
