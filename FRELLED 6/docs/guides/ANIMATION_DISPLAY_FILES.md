# Custom animations with individual display files
You can animate most parameters in FRELLED's GUI either directly within FRELLED itself, or externally using scripts. Scripts can be used in combination with the internal GUI or you can even avoid ever having to interact with FRELLED at all.
For instructions on using the GUI, see the help file accessible within FRELLED itself. 

**This guide covers how to use the external scripts.** 

Besides the option to avoid interacting with the GUI, the scripted approach allows you to animate parameters in arbitrary ways rather than FRELLED's (mostly) linear interpolation. 
You can also use scripts to **run animations fully prepared in the GUI.** This is very useful for large files : the internal GUI of FRELLED invokes a second instance, which means loading all the textures into GPU memory again, whereas this scripted method avoids this.

Note that the GUI has a key advantage : it allows you to load and animate multiple FITS volumes and/or particle components, whereas the template script described below allows only one of each.

### Workflow : Before you begin, READ THIS !
FRELLED is supplied with a template script (in [`examples/animate_display.py`](../../examples/animate_display.py)) for running animations. This can both prepare the files FRELLED needs to read in the parameters and render the animation, but also it can go straight to the rendering phase if you want to supply the parameter files yourself. The basic procedure is as follows (it will make more sense when reading the script itself) :
1) Choose whether you want to prepare the animation, in whole or in part, using the FRELLED-internal GUI, or whether you want to do this entirely using external scripts. Alter the template script or FRELLED file accordingly.
2) If necessary, modify the template script to actually animate the parameters you're interested in, i.e. by setting their values according to the frame.
3) Configure the script to produce the display files and run it.
4) Configure the script to render the animation and run it again. **Optionally, if you produce the display files yourself, you can start with this step directly.**
5) Submit the resulting animation to Cannes and receive eternal fortune and glory. Become snooty and pretentious.

## 1) Choose a starting point
You can start with a pre-prepared GUI animation or directly with a FITS (and/or particle) file. Some pre-animation setup is required depending on which route you choose.

#### For a GUI-prepared animation :
1. Set up your FITS volumes and/or particles, region, map and camera in FRELLED. Choose the image dimensions and "Movie location" for the resulting image sequence.
2. In "Animate ALL THE THINGS!", set the start and end displays for your required frame interval and use "Prepare animation". In this case, the start and end displays can have entirely identical values : they provide your starting settings and frame numbers rather than setting all the intermediate display values, which we'll set here.
3. Use the resulting `Animations/animation-.../animation.json` file as the setup animation in [`examples/animate_display.py`](../../examples/animate_display.py), i.e. change the value of the parameter `SETUP_ANIMATION` in the Python script (at the start of "User settings") to the path to the JSON file. 
   
That setup supplies the loaded FITS volumes (and/or particles), selected region, sets 2D/3D mode, projection, colour schemes, log choices, map family, image dimensions and other fixed settings – set these in FRELLED. The display files, which the script will produce, supply the numeric values (which may or may not change per frame) plus optional FITS filenames.

#### For FITS-only startup without the GUI :
Use the template script [`examples/animate_display.py`](../../examples/animate_display.py). It's probably a good idea to make a copy of this rather than editing the template directly ! **Keep this copy in the same directory as the original as it depends on that directory layout.**
Read through the "User-defined general parameters" section and edit the paths in `SETUP_ANIMATION`, (this must be set to `None` for this mode),  `DISPLAY_FOLDER`, and `CUSTOM_ANIMATION`.

There are various other settings available which are described later. First, for this FITS-only (or GUI-free) mode, pay particular attention to the parameters in the "FITS-ONLY SETTINGS" section. For example :
```python
SETUP_ANIMATION = None
FITS_FILE = r'C:\Data\cube.fits'
PROJECT_FOLDER = r'C:\My Project'
START_FRAME = 1
END_FRAME = 100
```
This will create a WholeCube region with an associated camera (for a particle-only setup, the camera view will enclose the intial particle distribution). No user-created Blender file or manual Blender interaction is needed, though Blender will still be run when rendering (stage 4, below). For setting the parameters used in the display, see stage 2 below. Don't run the script yet – there's more we need to edit first.

For reference, the additional settings for this GUI-free mode are given below. **Note that this is only a brief overview for each parameter :** a complete list of available settings for the parameters is given [here](../manual/ANIMATION_ENDPOINT_PARAMETERS.md); see also the template script.

| Name | Purpose |
| --- | --- |
| `ANIMATE_FITS` | Sets whether to use a single FITS file (`False`) or a numbered sequence e.g. "*_00N.fits" (`True`). |
| `VIEW_MODE`, `SLICE_PROJECTION` | `'3D'` or `'2D'`, with `'XY'`, `'XZ'` or `'ZY'` for 2D display. |
| `MAP_TYPE` | Selected map type, or `None` for no animated map. The template lists the available names. |
| `IMAGE_WIDTH`, `IMAGE_HEIGHT` | Image dimensions in pixels. |
| `OUTPUT_FORMAT` | `'PNG'` or `'JPEG'`. |
| `OUTPUT_FILE` | Image-sequence prefix, or `None` for `PROJECT_FOLDER/Movies/custom.png` (JPEG uses `.jpg`). |
| `INITIAL_DISPLAY` | Optional initial FITS appearance and fixed display choices. The supplied defaults select greyscale and linear opacity transfer. |
| `INITIAL_MAP` | Optional initial values and fixed choices for the selected map. |
| `INITIAL_CAMERA` | Optional initial camera settings. Empty uses automatic centring and region framing. |

The three `INITIAL_...` parameters are dictionaries, which use the (lower-case) parameter names in the [endpoint reference](../manual/ANIMATION_ENDPOINT_PARAMETERS.md). The supported numerical parameters set within these dictionaries, such as the opacity value, can be set within each frame, while other choices (e.g. colour scheme and map type) remain fixed throughout the whole animation. Other options use the normal empty-template/FITS-load defaults.

The generated setup is saved beside the folder set in `CUSTOM_ANIMATION`, with `Setup` added to the folder name. For example, `Animations/MyCustomAnimation` uses `Animations/MyCustomAnimationSetup`. The script reuses it between the separate write and render runs. If the startup settings or original input FITS change, choose a new `CUSTOM_ANIMATION` name for a fresh setup. **Existing generated or unrelated setup folders are protected from replacement.** Custom per-frame formula/file changes do not alter the startup settings.
The FITS-only settings are ignored when `SETUP_ANIMATION` points to a prepared animation.

## 2) Set the animation parameters
Good news ! This is the easy bit. To actually set the parameters you want to see animate, use your copy of `animate_display.py`. Note that the folder set in DISPLAY_FOLDER must (at this stage) be new. The folder in CUSTOM_ANIMATION can re-use an existing folder, but it must be inside the same project's `Animations/` folder.

The business end of this script is the `custom_values()` subroutine. Here you can set the parameter values in a simple way, i.e. as **PARAMETER = VALUE**. Simple ! The template script includes comments explaining what each parameter refers to. 

Setting an entry to `None`, or not declaring it at all, tells the script to use the value you set in the GUI or set above in the FITS-only setup mode.

Importantly, you can also set parameter values based on the current frame, using either `frame` directly or the variable `t` for time. The template script demonstrates this with an example for setting overall opacity:
```python
OPACITY = 0.1 + 0.7*t*t
```
Here, `t` is normalised, such that it runs from 0 at the first frame to 1 at the last, thus enabling you to work with the fraction of the animation without worrying about how far through the animation each frame actually is. You can use any Python calculation in this section, including your own interpolation functions or values read from another file.

## 3) Run the script to prepare the animation
Once you're happy you've set all the parameters to animate correctly, you now need to run the script to prepare the files FRELLED will use for animation. 

First, in your working copy of the script, set  `ACTION = 'write'`. Next, modify the name of the `animate_display.py` file to use your working version, then copy and paste the following into PowerShell – run this from the main FRELLED working directory (**PLACEHOLDER : REVIEW AT RELEASE PHASE**) :
```powershell
& '..\blender-5.2.1-windows-x64\5.2\python\bin\python.exe' '.\FRELLED 6\examples\YOUR_COPY_OF_animate_display.py'
```
This creates one `display_0001.txt`, `display_0002.txt`, etc. for every frame in the range you set (either in the GUI setup or using the FITS-only frame settings). You can even edit these manually, if you really want to. Remember that to generate another set after changing your formulas, you need to choose a new display folder.

When running the script with  `ACTION = 'write'`, keep the entries for `DISPLAY_FOLDER` or `CUSTOM_ANIMATION` as used in stage 2.

## 4) Run the animation 
To actually start rendering stuff, in your working copy of the script set `ACTION = 'render'` and run the script again. Simples !

When this runs, FRELLED reads your files, checks them, prepares a separate animation package and renders it. The output location comes from your setup animation. You can use existing directories to hold the output, but the script will refuse to overwrite existing images with the same output filenames.

It's probably common sense, but **if you're using a GUI-prepared animation setup, close that instance of FRELLED first**. This will ensure that you don't use more GPU resources than you absolutely need, which can be extremely important if you're rendering a large FITS file. 
Keep the script running until rendering finishes. Ctrl+C cancels and retains completed images.

Note that with `ACTION = 'render'`, the script also works if you write or generate the display files yourself, provided they're of the correct format (see below). 

## 5) Take the film world by storm
Add a pretentiously-minimalist soundtrack and a narration that drips with ennui. Submit the resulting moody commentary on the existential angst of FITS files to Cannes and collect awards. Win eternal fortune and glory.
_Instructions for becoming the next Christopher Nolan not included._

## Customisation : display file format
As mentioned, you can also provide the display files by producing them yourself by whatever incantations and/or Python scripts you prefer. The following guide covers the syntax of the files, their essential contents, and their organisation.

**FRELLED reads every `.txt` and `.json` file in the supplied folder.** This means the file order is not important, and names can be arbitrary : the value of the frame must be given as a parameter within the file; you can certainly include the frame as part of the file name for easier recognition, but it isn't necessary.

Text files must assign **one parameter per line.** Blank lines and lines beginning with `#` are ignored. Parameter values can be numbers, RGB lists, or quoted FITS filenames. For example in ASCII text format :
```text
# Exact display values for animation frame 2
FRAME = 2
OPACITY_MINIMUM = 0.001
OPACITY_MAXIMUM = 0.1
OPACITY = 0.275
BACKGROUND_RGB = [0, 0, 0]
SPECTRAL_STRETCH = 1.5
```
Or equivalently as a JSON file :
```json
{
  "FRAME": 2,
  "OPACITY_MINIMUM": 0.001,
  "OPACITY_MAXIMUM": 0.1,
  "OPACITY": 0.275,
  "BACKGROUND_RGB": [0, 0, 0],
  "SPECTRAL_STRETCH": 1.5
}
```
Only give exactly one file for every frame in the prepared frame range. If you're truly psychopathic, you can mix JSON and text files and the gods alone will be your judge. Unknown parameter names, repeated frames, missing frames, invalid numeric values and inappropriate map parameters are rejected. **Every file must include the `FRAME` parameter, which must be a positive integer.**

One small but important difference from using the template script : with the script, setting a parameter to `None` is exactly equivalent to omitting it entirely, i.e. the value set in the prepared setup will be used. When providing your own display files, you should instead omit the parameter entirely (this will use the prepared value, from the GUI or FITS-only parameters section, if it exists, or fall back to the FRELLED default values), as setting the value to `None` in this way – or in JSON `null` – is rejected.

**Parameter requirements :**
- Parameters in the display files must contain exact values only, not expressions.
- Numerical values use the GUI units.
- RGB lists have three components from 0 to 1.
- `SLICE` sets the displayed 2D slice separately from `FRAME`, with half values rounded upwards.
- Map levels use the prepared map's "Actual" or "Normalised" scaling. Only parameters relevant to the selected map type are accepted.

See the template script for descriptions of  the available parameters.

**Cameras :**
As well as controlling the data and map display parameters, you can also explicitly set the camera attributes, e.g. its orientation and field of view. The choice of using an orthographic or perspective-enabled camera, if not found from a GUI-prepared setup, is fixed using `INITIAL_CAMERA`. It cannot be altered partway through the sequence.

If you've created and/or animated the camera using the GUI or template script, note that values you set in the display file (e.g. altitude, azimuth, field of view) will override those settings, while omitted parameters will use their existing pre-prepared values.

Use `CAMERA_FOV` when working with an orthographic camera, or `CAMERA_PERSPECTIVE_FOV` when dealing with a perspective camera.

**FITS Files :**
You can directly specify the FITS file to load with the `FITS_FILE` parameter, which can vary from frame to frame for animating (say) a time series. Use quoted paths, for example `FITS_FILE = "C:/Data/cube_002.fits"`. Relative paths start beside that display file. If you don't provide a FITS file in the display files, FRELLED will use the pre-prepared value. If nothing was set anyway, FRELLED will cry and go and complain to your mum.

If using different files between frames, they must have matching grids and world coordinates. All required headers are checked before rendering. 

**Multi-volume display cannot entirely escape the need for using the GUI.** If you do need to use multi-volume display with custom display files, first export example display files, then find each volume's identification prefix, e.g. `VOLUME.abc123.OPACITY` or `VOLUME.abc123.FITS_FILE`. Use those same prefixes when generating your own files. These special prefixes only apply to volumes other than the active volume.


## Command line and Python reference guide
This section provides a quick summary of how to access the animation tools used by the template script. You can run these either using your regular Python installation or Blender's own bundled Python. To use these commands, start in the FRELLED installation folder containing the `frelled_animation` folder.

**Finding Blender's Python**
If you don't have a system installation of Python, you can find the path to Blender's own Python installation as follows :
1) Open Blender
2) Press Shift+F4 to open its Python console
3) Enter the following :
   
   ```import sys```
   
   ```print(sys.executable)```

This will give you something like :
```C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe```
Copy and paste this and use it instead of `python` in the commands below. Note that in PowerShell, you should give this a preceeding ampersand and enclose it in quotation marks, e.g. :
```& "C:\Program Files\Blender Foundation\Blender 5.2\5.2\python\bin\python.exe"```

**Exporting display files :**
Once you have an animation set up, you can export its display files into ordinary text format by :
```
python -m frelled_animation export-displays "C:/My Project/Animations/MySetup/animation.json" "C:/My Project/DisplayFiles"
```
This converts the default single JSON file into a series of .txt files, which are much more human-readable than one giant ugly-ass file. If you prefer, you can add the switch `--format json` to export to individual JSON files instead.

**Preparing animations from display files :**
You can also go backwards. If you have a set of display files prepared which you've set up yourself, you can convert them into the single JSON and setup.blend file that FRELLED requires for the animation with :
```
python -m frelled_animation prepare-displays "C:/My Project/Animations/MySetup/animation.json" "C:/My Project//DisplayFiles" "C:/My Project/Animations/Custom"
```
**Running the animation :**
Finally you can render the bloody thing with :
```
python -m frelled_animation run "C:/My Project/Animations/Custom/animation.json"
```
Other useful switches :

`run --start 20 --end 40` renders the designated frame range as long as that was prepared for animation.

`run --overwrite` explicitly allows replacement of existing images.

**Low-level Python information :**
Key parts of the scripts can be accessed directly with :
```python
from frelled_animation import export_display_files, prepare_display_files, run
 
export_display_files(setup_package, display_folder)
# Inspect/edit the files, or generate your own files in display_folder.
package = prepare_display_files(setup_package, display_folder, new_package_folder)
job = run(package)
result = job.wait()
```
`display_parameters(package, frame)` returns a dictionary with the readable names for one frame.

`read_display_file(path)` and `write_display_file(path, values)` read and write individual files. 
The writer won't replace filers unless `overwrite=True` is explicitly supplied.

Preparation copies the supplied values into the new animation. It also saves readable input snapshots in that package's `DisplayFiles/` folder. Rendering uses the prepared values. Editing the original files or the snapshots afterwards requires preparing another package. The package travels with ordinary project copies. Its input FITS files and the FRELLED/Blender installations remain external dependencies, as for GUI animations.

For creating an animation directly from FITS or a saved viewer with endpoint settings, see [`animate_display_endpoints.py`](../../examples/animate_display_endpoints.py).
