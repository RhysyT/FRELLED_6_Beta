# Region setup

The heart of analysing data in FRELLED is by creating a so-called region object. These perform two essential functions :

1) They can highlight or hide specific parts of the data, useful for source extraction. 

2) They can be used wherever an analysis task needs to be limited to a specific part of the data, e.g. summing the flux within a single source or generating a map from a limited velocity range.

## Creating and naming regions

To create a new region, first place the 3D cursor where you want it to appear (see the "Navigation" help file). If you forget to do this, or the location isn't quite right, don't worry, you can move the region later as well. Then give it a name in the "Name" entry field. For the love of God, please don't stick with the default "Name" as it's unbearably boring. When ready, press "Add" to actually add the region, but it's probably worth reading on a bit first.

Regions are named with a simple prefix and a numerical counter, e.g. the default first region created will be "Name_001". You can manually set the counter in the slider, so if you're feeling really crazy, you could start with Name_002. Exciting stuff ! More fun is the dropdown menu that lets you set region shape (for new regions). You can also use the "Rename" button if you decide that "SuperMegaAwesomeGalaxy" is better than "Name".

Most region shapes are self-explanatory, but "Whole Cube" is a special case. This sets up a region of the exact dimensions of the data set, useful if you need to map or analyse the entire data set. Whole Cube regions can be manipulated in the same way as other regions (see below), but note that they set their prefix automatically to "WholeCube" and this cannot be altered by the user.

Renaming will preserve the numerical suffix if possible. Likewise, adding a new region will respect the user's naming choice unless a conflicting full region name already exists. In that case, adding a new region will increment the counter until a suitable gap is found, as will the renaming operation. Unselected regions are never automatically renamed.

## Region management

Regions can be added, deleted, selected, and imported/exported from and to external files. Right click in the 3D display on or near a region to select it. Hold "Shift" to select multiple regions. Alternatively, set the numerical counter to 0 and use "(Un)select" to select all regions with the given prefix.

If you have one or more regions of the specified prefix already selected, "(Un)select" with the counter at 0 will first unselect them, then a second click will select all regions (in both cases, regions with a different prefix are not affected). If the counter is at any other value, the requested region will always be added or removed to the current selection without affecting the other object's selection state.

NOTE : In 2D mode, regions are automatically hidden such that only those intersection the current viewing plane are visible. For example, suppose in the sky projection you inspect the channel at 500 km/s. A region which spans the range 450–550 km/s will be shown, but a region spanning 510–610 km/s would not. "(Un)select" has special functionality in this case, revealing a selected region for navigation purposes (see the "Navigation" panel). Changing the frame restores the regions ordinary visibility state.

"Delete" does exactly what you'd expect it to do, unless you were expecting it to give you an electric shock, in which case, good news ! It won't do that.
... it does, however, not just delete the region itself, but also any associated maps and other objects derived from it. But hopefully this is exactly what you'd want it to do.

"Import" and "Export" allow regions to be transferred between FRELLED files. "Export" produces three files from the selected regions :

– "BlenderMask.txt" stores the region data using pixel coordinates

– "WCSMask.txt" stores the region data using world coordinates

– "QuickCat.txt" produces a simplified, human-readable version of "WCSMask" that acts as a crude source catalogue.

These files are numbered incrementally whenever produced (e.g. "_00N.txt") so that you don't accidentally overwrite any critical data.

Both the mask files account for region shape as well as object scaling and rotation. 
"Import" reads either a BlenderMask or WCSMask file. If an imported name conflicts with an existing object, choose "Skip" to skip that region or "Renumber" to import it with the next available counter. Choices can be applied individually or to all conflicts. Existing objects are retained and never deleted or renamed.

## Region display

Regions can be shown as solid or wireframe outlines using the Wire/Solid toggle. Their colour can be changed using the colour picker, default black. Wire objects which are set to very dark colours are automatically brightened for visibility, but solid objects are given their exact colour.

Selected regions are given an orange outline while the active object is given a more yellowy colour. Which object is active doesn't make much difference for region operations, except that this is the object whose name is displayed in the upper left of the 3D display. When creating a region map (see "Region mapping"), wireframe view is enabled by default to ensure the map can actually be seen.

All three of these settings (the toggles and colour picker) affect both new and existing selected regions.

## Manipulating regions

Regions can be moved, rescaled, and rotated as follows. Once any of these operations is initiated, press X/Y/Z on the keyboard to constrain it to that axis. Left click accepts the operation while right click cancels without implementing the change. You can also type a value to apply that specific amount to the operation, while it's in progress.

All three operations are initiated using the keyboard, with the operation itself controlled by mouse movement (or typing a number) :

– Move : Press "G" (for "grab")

– Scale : Press "S"

– Rotate : Press "R".