# Custom animations with individual display files

You can give FRELLED an exact set of values for every animation frame. Write
these yourself, generate them from a table, or calculate them with your own
Python script. For example, you can make opacity increase slowly at first and
then rapidly, without relying on FRELLED's interpolation.

The ordinary GUI animation controls continue to work as before.

## Choose a starting point

You can start with a prepared GUI animation or directly with a FITS file.

For a prepared GUI animation:

1. Set up your FITS volumes, region, map and camera in FRELLED. Choose the image
   dimensions and "Movie location" for the resulting image sequence.
2. In "Animate ALL THE THINGS!", record the start and end displays for your
   required frame interval and use "Prepare animation". The two displays can
   have identical values. They provide your starting settings and frame numbers.
3. Use the resulting `Animations/animation-.../animation.json` as the setup
   animation in [`examples/animate_display.py`](../examples/animate_display.py).

That setup supplies the loaded volumes, selected region, 2D/3D mode, projection,
colour schemes, log choices, map family, image dimensions and other fixed
settings. Choose those in FRELLED before preparing. The display files supply
the numeric values that stage 16 supports animating, plus optional FITS filenames.
Other regions and map families retain their prepared settings.

For FITS-only startup, set `SETUP_ANIMATION = None` in the template and fill in
the FITS-only settings. For example:

```python
SETUP_ANIMATION = None
FITS_FILE = r'C:\Data\cube.fits'
PROJECT_FOLDER = r'C:\My Project'
START_FRAME = 1
END_FRAME = 100
```

This creates a WholeCube region and a camera centred on it. No user-created
Blender file or manual Blender interaction is needed. The script uses the
maintained empty FRELLED template internally and saves the generated setup.
Blender still runs automatically and requires the usual graphics support.

The additional FITS-only settings are:

| Name | Purpose |
| --- | --- |
| `ANIMATE_FITS` | `False` uses one FITS file. `True` follows numbered filenames. |
| `VIEW_MODE`, `SLICE_PROJECTION` | `'3D'` or `'2D'`, with `'XY'`, `'XZ'` or `'ZY'` for 2D display. |
| `MAP_FAMILY` | Selected map family, or `None` for no animated map. The template lists the available names. |
| `IMAGE_WIDTH`, `IMAGE_HEIGHT` | Image dimensions in pixels. |
| `OUTPUT_FORMAT` | `'PNG'` or `'JPEG'`. |
| `OUTPUT_FILE` | Image-sequence prefix, or `None` for `PROJECT_FOLDER/Movies/custom.png` (JPEG uses `.jpg`). |
| `INITIAL_DISPLAY` | Optional initial FITS appearance and fixed display choices. The supplied defaults select greyscale and linear opacity transfer. |
| `INITIAL_MAP` | Optional initial values and fixed choices for the selected map. |
| `INITIAL_CAMERA` | Optional initial camera settings. Empty uses automatic centring and region framing. |

The three `INITIAL_...` dictionaries use the lower-case parameter names in the
[endpoint reference](ANIMATION_ENDPOINT_PARAMETERS.md). Their values apply to
both ends of the generated setup. Your per-frame assignments in `custom_values`
can then replace the supported numeric values. Fixed settings such as colour
scheme or map family come from this setup. Other options retain the normal
empty-template/FITS-load defaults.

The generated setup is saved beside `CUSTOM_ANIMATION`, with `Setup` added to
the folder name. For example, `Animations/MyCustomAnimation` uses
`Animations/MyCustomAnimationSetup`. The script reuses it between the separate
write and render runs. If the startup settings or original input FITS change,
choose a new `CUSTOM_ANIMATION` name for a fresh setup. Existing generated or
unrelated setup folders are protected from replacement. Custom per-frame
formula/file changes do not alter the startup settings.

The FITS-only settings are ignored when `SETUP_ANIMATION` points to a prepared
animation.

## Use the template

Set your chosen startup settings and the output folders in `animate_display.py`. The display folder
must be new. The custom animation folder must also be new and must be inside
the same project's `Animations/` folder.

The `custom_values` section contains ordinary `PARAMETER = VALUE` assignments,
with a comment explaining each parameter. `None` keeps the value from your
prepared animation or generated FITS-only setup. The supplied example changes overall opacity:

```python
OPACITY = 0.1 + 0.7*t*t
```

Here `t` runs from 0 at the first frame to 1 at the last. `frame` is the actual
frame number. You can use any Python calculation in this section, including
your own interpolation functions or values read from another file.

Run with `ACTION = 'write'` first. From this checkout's root, in PowerShell:

```powershell
& '..\blender-5.2.1-windows-x64\5.2\python\bin\python.exe' '.\FRELLED 6\examples\animate_display.py'
```

This creates one `display_0001.txt`, `display_0002.txt`, etc. for every frame in
the prepared interval. Each contains the evaluated setup settings, with your
custom assignments applied. Inspect or edit them before proceeding. To generate
another set after changing your formulas, choose a new display folder.

Then set `ACTION = 'render'` and run the script again. FRELLED reads your files,
checks them, prepares a separate animation package and renders it. The output
location comes from your setup animation. Existing output images are refused.
If using a GUI-prepared animation, close that viewer first to release its GPU
resources. Keep the script running until rendering finishes. Ctrl+C cancels and
retains completed images.

If another script already supplies your display files, you can start directly
with `ACTION = 'render'`. FITS-only mode creates its setup automatically on this
first render run too. Its `START_FRAME`/`END_FRAME` must match the files you supply.

## Write the files yourself

Text files contain one assignment per line. Blank lines and lines beginning
with `#` are ignored. Values are numbers, RGB lists, or quoted FITS filenames:

```text
# Exact display values for animation frame 2
FRAME = 2
OPACITY_MINIMUM = 0.001
OPACITY_MAXIMUM = 0.1
OPACITY = 0.275
BACKGROUND_RGB = [0, 0, 0]
SPECTRAL_STRETCH = 1.5
```

The equivalent JSON file is a flat object with the same names:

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

Supply exactly one file for every frame in the prepared interval. File names
can be arbitrary. The `FRAME` value determines their order. FRELLED reads every
`.txt` and `.json` file in the supplied folder, so keep other documents elsewhere.
Text and JSON files may be mixed. Unknown names, repeated frames, missing frames,
invalid numeric values and inappropriate map parameters are rejected.

An omitted parameter keeps its value from the prepared animation at that
frame. A supplied value overrides it exactly, including at the first and last
frames. No interpolation is applied between your supplied values. To control
everything explicitly, export a full set first and edit those files.

Numbers use the GUI units. RGB lists have three components from 0 to 1. Map
levels use the prepared map's "Actual" or "Normalised" scaling. `SLICE` sets the
displayed 2D slice separately from `FRAME`, with half values rounded upwards.
Only parameters relevant to the selected map family are accepted. The template
and exported text comments describe the available parameters.

Explicit camera assignments use the managed camera controls. For an animated
camera, exported files already contain the evaluated poses, including turns.
Importing those poses replaces "Frames/turn" with those exact per-frame angles.
A fixed camera is exported without camera assignments, retaining its saved pose.
Supplying camera assignments enables managed poses even if the setup camera was
fixed. Only the FOV corresponding to the prepared camera projection is used.

`FITS_FILE` optionally selects the active volume's input for that frame. Use
quoted paths, for example `FITS_FILE = "C:/Data/cube_002.fits"`. Relative paths
start beside that display file. Different files must have matching grids,
calibration and sampling. All required headers are checked before rendering.
For other loaded volumes, exported parameter names have a stable ID prefix,
such as `VOLUME.abc123.OPACITY` or `VOLUME.abc123.FITS_FILE`. Retain those prefixes
when generating your own files. The active volume uses the unprefixed names.

Files contain values only. Put expressions such as `0.1 + 0.7*t*t` in your
generator script. Write the resulting number into the display file.

## Command line and Python interface

From the FRELLED installation folder, with ordinary Python:

```text
python -m frelled_animation export-displays "C:/My Project/Animations/Base" "C:/My Project/Animations/DisplayFiles"
python -m frelled_animation prepare-displays "C:/My Project/Animations/Base" "C:/My Project/Animations/DisplayFiles" "C:/My Project/Animations/Custom"
python -m frelled_animation run "C:/My Project/Animations/Custom"
```

Add `--format json` to `export-displays` for JSON output. `run --start 20 --end 40`
renders part of the prepared interval. `run --overwrite` explicitly allows
replacement of existing images.

The equivalent Python calls are:

```python
from frelled_animation import export_display_files, prepare_display_files, run

export_display_files(setup_package, display_folder)
# Inspect/edit the files, or generate your own files in display_folder.
package = prepare_display_files(setup_package, display_folder, new_package_folder)
job = run(package)
result = job.wait()
```

`display_parameters(package, frame)` returns a dictionary with the readable
names for one frame. `read_display_file(path)` and
`write_display_file(path, values)` read and write individual files. The writer
refuses replacement unless `overwrite=True` is explicitly supplied.

Preparation copies the supplied values into the new animation. It also saves
readable input snapshots in that package's `DisplayFiles/` folder. Rendering uses
the prepared values. Editing the original files or the snapshots afterwards
requires preparing another package. The package travels with ordinary project
copies. Its input FITS files and the FRELLED/Blender installations remain external
dependencies, as for GUI animations.

For creating an animation directly from FITS or a saved viewer with endpoint
settings, the earlier example is retained as
[`animate_display_endpoints.py`](../examples/animate_display_endpoints.py).
