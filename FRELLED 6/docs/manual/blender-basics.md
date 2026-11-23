# Brief Blender Basics
Blender is primarily designed for graphics artists. The FRELLED scripts completely overhaul Blender's interface in an attempt to make this more astronomer-compatible, but it still helps to be familiar with some of the basics. In particular, FRELLED is designed from the ground up around displaying data in 3D, which takes a little getting used to.

General Blender behaviour worth noting : **Left click** accepts and completes any operation. **Right click** cancels, undoing any action you were performing. **CTRL+Z** will undo any operation after the fact.

## Navigation
You can navigate within your data using a combination of the keyboard and mouse. There's also a dedicated [Navigation panel](../help/analysis-navigation.md) where you can navigate using world coordinates and find the positions of known objects.

### Mouse controls
- Scroll wheel : zoom in and out
- Shift+wheel button drag : pan
- Wheel button drag : rotate
- Shift+scroll wheel : pan vertically
- CTRL+scroll wheel : pan horizontally
- CTRL+middle button drag : smoothly zoom in and out
- Left click : place the 3D cursor at the mouse position on the screen

### Keyboard shortcuts
- ALT+Home centres : the view on the 3D cursor
- Del (or period) key : centres the view on the mean position of all selected objects
- A : toggles between selecting and unselecting all available objects (not all objects are selectable)

#### On the numerical keypad :
- 5 : toggle between perspective and orthographic view
- 1 : face-on "XY" projection, usually the sky view (RA-Dec)
- 7 : top-down "XZ" projection, usually RA-velocity (or spectral axis)
- 3 : side view "ZY" projection, usually Velocity-Dec
- CTRL+\[1,7,3\] : same projections as above but from the opposite direction
- 2, 4, 6, 8 rotate the view in 5 degree increments

## Manipulating objects
Objects in FRELLED can be created using the Analysis and Figures tab. For example, you can create _regions_ to analyse specific parts of the data. Select an object by right clicking on or near it; it should have an orange outline. When an object is selected :
- G : "grab" the object to move it around with the mouse
- S : Scale the object to change its size
- R : Rotate the object

With any of those transformations active, press X, Y, or Z to constraint the action to that axis. Left click will finalise and accept that transformation while right click will cancel it, restoring the object to its previous position.

## Configuring the GUI
Panels can be collapsed and expanded with the little triangles at their top-left. The default settings have been chosen to hide all the non-essential and more advanced features.

You can move the panels up and down by left-dragging the rectangular dots in their upper right corner. CTRL+wheel drag with the mouse over a panel will zoom in and out if you need to change the text size.

Click the tabs on the left to reveal extra FRELLED controls, enabling analysis of the data, creating figures and animations, and project management control.

## File management
FRELLED can load FITS files from anywhere on disk. Within FRELLED, you can create various objects to manipulate, and you may need to fine-tune the display settings to get a clear view of your data. To save your work, save the .blend file itself. For this, use Blender's own file manager from the usual File menu. Use FRELLED's own ["Main data controls" panel](../help/display-main.md) for choosing which FITS files to display.

Much more detail on this is given in the [project management section](../help/management-projects.md). The important thing to remember is that the .blend holds all the objects and settings you choose, whereas the original FITS file remains completely separate.
