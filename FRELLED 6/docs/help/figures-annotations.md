# Region annotations

Here you can add text labels and marker objects to annotate your region for presentations and publications. Be sure to add a big label, "MADE WITH FRELLED", if you want to win extra brownie points.

## Adding and configuring annotations

Ensure a single region is selected. Choose the annotation type you want to add from the dropdown menu. Place the 3D cursor where you want the annotation to appear and press "Add" to generate it. You can move them afterwards by selecting them and pressing "G" on the keyboard (see "Region setup" panel help for more details on working with objects).

Most annotations are fixed symbols (arrow, cross, plus, box, circle/torus) for which you can select the colour with the colour picker and adjust their scale. Three are a bit special :

- Beam / Beam line : These generate either an ellipse or a line based on the beam parameters present in the FITS header. Use the editor in "Coordinate configuration" if the parameters are missing. Note that their scale can be changed afterwards, but you can restore this by setting scale to 1.0

- Text : This will create the text you can set in the accompanying text box. Altering the text here only alters the text of new annotations. To edit existing text, select the text object in the 3D viewport and use the keyboard tab key to enter edit mode. Press tab again to exit edit mode.

To alter existing annotations, select their parent region and ensure its annotation type is set in the dropdown menu. You can then alter their colour and scale interactively. Note that these settings will apply to ALL such annotations associated with the selected region.


## Operations

"Hide" and "Delete" require the annotation object itself, rather than its parent region, to be selected. They do exactly what they sound like.

To show all the annotations associated with a region, select that region and deactivate "Hide".
