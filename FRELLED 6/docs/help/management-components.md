# Visibility and selection

These controls allow you to set whether individual components in the file are visible and/or selectable. This is primarily aimed at debugging and development : FRELLED sets the visibility and selectable status of objects automatically, and overriding this is normally only required when things go wrong. Note that visibility applies to both the real time 3D view and rendered images, e.g. saved figures.

– FITS images and main axes : You can set the status of these components directly in the main window. The FITS image planes are not normally user-selectable, but if you want to do something funky with them, now's your chance. The main axes selection capability may be more useful, allowing you to manually reposition individual labels or edit their text. Redrawing the axes will override these adjustments.

- Individual components : The button opens a small pop-up window giving selection and visibility checkboxes for all the major components FRELLED can generate, regardless of whether any are actually present in the current file. Note that visibility here doesn't override individual settings, for example the visibility state set in the "Region mapping" panel.

- Object : Here you can choose from a full list of individual objects in the FRELLED file. Start typing to narrow the choices available; you can also type the full name of the object if you know it. Visibility and selectability checkboxes underneath the object field apply to this single object. Note that the object's component type, accessible via the "Individual components" option, must itself be visible/selectable for these to apply.

- Centre view : These two buttons centre the view either on the specified individual object or on the 3D cursor.
