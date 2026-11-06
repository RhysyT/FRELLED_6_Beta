# Blender controls

These tools provide access to some "under the bonnet" features mainly useful for debugging and development. You don't normally need to use this panel unless things go wrong, though the "View and projection updates" option is an exception.

- "Standard Blender tools" : this restores some of the standard Blender GUI options which are ordinarily suppressed to prevent scaring astronomers. For example, mesh editing operations and tool operations are routinely used by graphics artists but clutter the interface for astronomical data analysis.

- "Live display updates" : this controls some of the handlers from GUI operations, e.g. the display control sliders for opacity and colour. Disabling this will mean these no longer affect the display, and the cursor will no longer track the FITS data in 2D mode. This is seldom useful except for debugging.

- "View and projection updates" : this controls the background check on which FITS projection should be currently visible based on the current viewing orientation. Disabling this can help performance, though it will lock the view to only show the current projection.

- "Verbose mode" : if enabled, routine warnings and other messages which are usually suppressed in the console will be displayed once again (applies only to new messages). Most of these should be non-fatal, but enabling this may help with diagnosis when things go wrong... though of course, they never will.

- "Save console log" : if enabled, this will save a log of all console output, including warning and error messages, to a file. If a file is not specified, it will create a file in the Jobs/Logs directory, named YYMMDD_HHMMSS_log.txt. If a specified file already exists, messages will be appended rather than overwriting existing contents.
