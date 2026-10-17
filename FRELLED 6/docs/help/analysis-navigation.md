# Navigation help

This panel shows and controls the coordinates of the 3D cursor. The cursor is placed by left clicking anywhere in the 3D window. How this interacts with the values in this panel depends on the settings employed here.

## Cursor coordinates and automatic updates

The "Auto" button is disabled by default. This means that placing the cursor doesn't update ANY values shown in this panel. The advantage of this is that you always have a record of the coordinates available, making it easier to return to previous positions. With this disabled, adjusting the world coordinates in this panel does not change the cursor position, but changing the pixel values updates the cursor in real time.

With "Auto" enabled, the cursor position and entry fields in this panel have direct links. Changing the cursor position in the 3D view updates all of the entries here, and vice-versa. Enabling "Auto" immediately updates the entry fields with the current cursor location.

## Source lookup

Enter a common source name in the entry field and use "Resolve source" to retrieve its coordinates from SIMBAD (with a fallback to CDS' Sesame). Both sky and spectral coordinates will be retrieved, if available. If the source can't be found, the coordinates aren't updated at all.

If "Auto" is enabled, "Resolve source" will automatically alter the cursor position. If it's disabled, only the coordinate entry fields will be updated (see below).

## Sky, spectral and pixel coordinates

You can set whether to use equatorial or Galactic coordinates with the toggle buttons, independently of the scheme used for the cube axes. This will change the text labels for the entry fields accordingly and also switch between time-based sexagesimal HH:MM:SS.SS for RA and degree-based sexagesimal DD:MM:SS.SS for Galactic longitude coordinates.

As well as the three individual components for each coordinate's sexagesimal entry, fields are also provided for the fully decimal versions. Note that these use decimal degrees of arc for RA, not decimalised time.

With "Auto" disabled, altering any of the world coordinates here updates its counterparts, e.g. altering the decimal Declination field automatically updates its sexagesimal entries, but the pixel values are not adjusted. Equally, altering the pixel values doesn't change any of the world coordinate entries.

## Finding your way around

If "Auto" is disabled, use "Where Am I ?" to retrieve the cursor's current world coordinates, also updating the pixel entry fields. "Take me there !" places the cursor at the specified coordinates.

It may seem that enabling "Auto" is much more intuitive. And it is ! But disabling it allows some key functionality. For example, suppose you find a particularly interesting source. Pressing "Where Am I ?" updates the coordinates, but then you realise you need to add a new region somewhere else. Once that's done, you can use "Take me there !" to restore the cursor to its previous position.

NOTE : Press "Alt+Home" on the keyboard to centre the view on the cursor. 

## Centre, peak and viewing direction

"Centre cursor" is useful if you get lost and put the cursor somewhere where you can't see it any more. This just puts it back at the centre of the cube.

"Peak cursor" is extremely useful for source extraction and inspection. This places the cursor at the peak value of the data along the nearest major viewing angle. Note that this uses the Display cube rather than the Analysis cube.

The viewing direction controls let you toggle between perspective and orthographic mode and also quickly switch to the major viewing angles. Typically :

– XY : The sky projection

– XZ : The RA-velocity projection

– ZY : The Declination-velocity projection.

These buttons have extra functionality in 2D mode. If you select a single region using "(Un)select" ("Region setup" panel), it will be temporarily revealed even if it would be normally hidden by the image plane. The XY/XZ/ZY buttons will then not only change the projection, but also change the current frame (i.e. the current slice of the data) to correspond to the center of that region in the chosen projection.