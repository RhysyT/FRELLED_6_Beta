# Show me the data !
Hate reading reference guides ? Let's get on with it then.

To load a FITS file into FRELLED, first use the little highlighted file browser icon to choose a file.
![Main Data Controls](MainDataControls.png)
Then, press "Load data", and wait. That's it. That's all you have to do. 
The "Load data" button does some simple estimates to ensure that you should get a reasonable display of your data. Note that you can switch to 2D mode (and back to 3D) at any time and the view will update automatically.
Move around your data by zooming with the scroll wheel, wheel-click-drag to rotate, shift+wheel to pan. Left click places the 3D cursor – see "Navigation made easy" below for why you'd want to do this.

## Controlling the display
If the default doesn't look nice enough, you can fine-tune the appearance of the data using the "Display controls" panel :
![Display controls](DisplayControls.png)
The best way to get a feel for how this works is to actually use it. A few things which may not be so obvious :
- The "Colour picker" chooses the base colour of the material. If you use the default "Grey" colour scheme then is effects will be obvious. Using more complex colour schemes may give more… unpredictable results.
- Numerical entry fields in Blender can be adjusted by left-click-drag, or single left click to type an exact value.
- The minimum and maximum opacity sliders set the data value corresponding to what's shown as fully transparent and what's shown as the value of the "Opacity" slider above. In the above default setup, all data values below zero would be invisible, while all those at one or greater would be shown with an opacity level of 0.1. This opacity level is usually a good default, as it means that everything is clearly visible while the brighter values don't obscure the faintest values too much.
- You can enable the "Different" checkbox to have different mappings of the data from colour and transparency. Also, if you set the maximum value to be greater than the minimum, this will reverse the colour scheme.
- The above applies to using the default "Standard accumulation" intensity shader. You can also change this to, for example, maximum. This will then show the peak data value along the line of sight instead of the standard accumulation of values. You'll need to play around with the other settings to get the most out of this. For the example M33 file, the following settings work well with maximum intensity shading : **Opacity -> Logarithmic; Opacity range 0.0001 -> 1.0; Opacity 1.0**.

Everything has tooltips and the accompanying [help file](../help/display-controls.md) goes into much more detail.

## Optional : behind the scenes
You might be wondering what the other options in the "Main display controls" panel are for if loading the data is so easy. These exist to control exactly how FRELLED converts its data from the original FITS file into the image files (typically PNGs) it actually loads. When you run "Load data", all these values are overridden. Use "Manual load" to use the exact configuration instead. The basics are as follows :
- The "Manual data range" entries set the minimum and maximum values of the data mapped into the PNGs. Once exported, changing these values requires the data to be exported again, which is slow and annoying.
- "Get data levels" attempts to make it easier to find good values to export. This finds the percentile range set by the two accompanying sliders (defaults 50% and 95%).
- None of this is usually necessary, as the numerical precision of the exported data is sufficient that you can just adjust the displayed values after the fact. An exception is why you have a few really extreme outlying values. In that case the PNGs may not have sufficient encoding precision to properly handle the data, leading to hideous quantisation artifacts, and changing the exported range can be essential. 

For the nitty-gritty details of why this can be extremely important, see the ["Encoding and performance controls" help file](../help/management-encoding.md). 

## Fantastic files and how to hide them
You'll also notice that you can hide the data with the "Show FITS" checkbox in the "Display controls" panel above. Once you've added other objects into FRELLED, this can be extremely helpful. 
What about the axes ? You can hide these too. For that, expand the "Coordinate configuration" in the top right of the 3D viewport :
![Coordinate configuration](CoordinateConfiguration.png)
Use the "Hide" toggle to hide and reveal the axes, if they're annoying you or whatever. The rest of the options here allow you to change the coordinates/conventions used for plotting the axes. You shouldn't have to use these very much, but you can if you want to.

## Navigation made easy
Finally, a word on finding your way around. For this, use the Navigation panel :
![Navigation](Navigation.png)
Note that by default, when you left click in the 3D viewport to position the 3D cursor… exactly sod-all happens here. However, if you click "Where Am I ?", the coordinate boxes will update to show you where the cursor is. You can also click "Auto" to have this happen automatically.
You might wonder why you wouldn't want the coordinates to always update. The reason is that if you find an interesting source but need to move the cursor, you can first do "Where Am I ?" to find its current position, move the cursor, then press "Take me there !" to restore it to its final position.
"Centre cursor" simply places the cursor in the centre of the cube, which is handy if you get lost. **ALT+Home** recentres the view on the cursor.
"Peak cursor" positions the cursor at the position of the brightest pixel along the nearest major viewing angle to the current line of sight. This is extremely useful in [source extraction](visual-source-finding.md) !
The "Views" section automatically set the major viewing angles. Typically, "XY" is the sky projection, "XZ" is RA-Vel, and "ZY" is is Dec-Vel.

**Note than in 2D mode the views control options have special functions.** In particular, if you have a single region selected, they'll automatically set the displayed data slice to correspond to the centre of that region in the requested projection.