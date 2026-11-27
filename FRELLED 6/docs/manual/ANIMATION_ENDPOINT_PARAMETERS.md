# Parameters for animate_display_endpoints.py
**NOTE : AI-Generated**

This lists the user settings accepted by the endpoint scripting interface.
The example is [`animate_display_endpoints.py`](../../examples/animate_display_endpoints.py).
You can add settings to its `CONFIG` dictionary to animate more than opacity.
Names are case-sensitive and use the spelling shown here.

The capitalised names near the top of the example are convenient Python
variables. The lower-case names inside `CONFIG` are the actual FRELLED settings.
You can introduce your own Python variables and use them in `CONFIG`.

## Variables already provided in the example

| Variable | Purpose |
| --- | --- |
| `FITS_FILE` | FITS input filename. |
| `PROJECT_FOLDER` | Project directory for assets, prepared animations and output. |
| `START_FRAME`, `END_FRAME` | First and last animation frames, both included. |
| `ANIMATE_FITS` | Whether to advance through numbered FITS files. The supplied example sets this to `True`. Set it to `False` to use one FITS file. |
| `START_OPACITY`, `END_OPACITY` | Opacity at the first and last frames. |
| `CAMERA_ALTITUDE`, `CAMERA_AZIMUTH` | Camera angles in degrees. |
| `CAMERA_DISTANCE` | Distance from the camera to its target, in Blender world units. |
| `CAMERA_TARGET` | Target `(X, Y, Z)` in Blender world coordinates. |
| `CAMERA_FOV` | Orthographic field of view in Blender world units. |
| `OUTPUT_FILE` | Output image-sequence filename, with a frame number added automatically. |

`INSTALLATION` and `CONFIG` are constructed by the script. `INSTALLATION` locates
the FRELLED code. Edit the contents of `CONFIG` as described below.

### Particle parameters

For a GUI-prepared animation, these three names can also be added inside
`custom_values()` in your copy of [`animate_display.py`](../../examples/animate_display.py).
They are supported by FRELLED but are not yet included in the unchanged template.
They refer to the particle component selected when "Set end display" was used.
For particle-only setups, set the example's existing FITS `OPACITY` formula to
`None`, since there is no FITS volume to apply it to.

| Name | Purpose |
| --- | --- |
| `PARTICLE_OPACITY` | Custom base opacity (0 to 1), or the opacity multiplier (at least 0) when a data column is selected. |
| `PARTICLE_RGB` | Custom `[red, green, blue]`, each from 0 to 1. Used when "Custom" colour is selected. A column's colour scheme remains fixed. |
| `PARTICLE_SIZE` | Custom particle size, or the size multiplier when a data column is selected. Uses the GUI units and must be at least 0.0001. |

Other components use `PARTICLE.<component ID>.OPACITY`, `.RGB` and `.SIZE`.
Export example display files to obtain their exact prefixes. Omitting a value
uses the prepared animation's value. GUI endpoints interpolate these values
linearly. Particle display mode, column choices, colour scheme and other fixed
particle settings use the recorded end display throughout.

The endpoint `CONFIG` interface uses
`'particles': {'active': {'opacity': 0.5, 'colour': [1, 0, 0], 'size': 1.0}}`
inside `start` or `end`. A component ID can replace `'active'`.

## Overall CONFIG settings

| Name | Value and purpose |
| --- | --- |
| `fits` | FITS filename to load into the maintained empty FRELLED template. If needed, preparation creates a WholeCube region and its camera. |
| `viewer` | Saved FRELLED `.blend` filename to use instead. Normally use either `fits` or `viewer`. Supplying both loads the viewer and then imports `fits` through the normal load operation. |
| `project` | Project directory. Without this, an existing viewer retains its project. A new setup derives a project from the preparation destination. Explicitly setting it is clearest for a standalone script. |
| `mode` | `'3D'` or `'2D'`. Omit to retain the loaded viewer/template mode. |
| `region` | Existing region object name. If it is omitted or not found, preparation tries the current region/camera context, then creates a WholeCube region if necessary. |
| `product` | Selected map family, listed below. `None` means no animated map. |
| `animate_fits` | `True` advances the active volume through a numbered FITS sequence. `False` uses a fixed source unless `sequences` explicitly supplies alternatives. |
| `animate_camera` | `True` enables managed camera motion. `False` retains the end camera pose and FOV throughout. |
| `image` | Fixed image settings, listed below. |
| `camera` | Shared camera settings, listed below. These are applied to both endpoints. |
| `start`, `end` | Dictionaries containing the endpoint settings described below. |
| `sequences` | Optional explicit FITS sequences for the active volume or existing volume IDs. |
| `overrides` | Optional exact numeric values for individual frames. |
| `output` | Output `path` and `format`, described below. |

Supported `product` values are:

| Value | Map |
| --- | --- |
| `None` | No animated map |
| `'FLUX'` | Integrated flux |
| `'PEAK'` | Peak flux |
| `'MOMENT1'` | Moment 1 |
| `'MOMENT2'` | Moment 2 |
| `'FLUX_CONTOURS'` | Integrated flux contours |
| `'PEAK_CONTOURS'` | Peak flux contours |
| `'RENZOGRAM'` | Renzogram |
| `'ISOSURFACES'` | Isosurfaces |

Other map families are outside this animation interface.

## Endpoint dictionaries: start and end

Each endpoint accepts the following groups:

| Name | Purpose |
| --- | --- |
| `frame` | Positive integer animation frame. The end must exceed the start. |
| `display` | Active FITS volume's display settings. |
| `export` | Active volume's requested FITS image-export bounds. |
| `global` | Spectral stretch, heightfield scale and background. |
| `camera` | Camera settings for that endpoint. |
| `map` | Settings for the selected map family. |
| `particles` | Particle opacity, colour and size, keyed by component ID or `'active'`, as described above. |
| `slice` | Displayed 2D slice, independently of animation frame. Starts at 1. Interpolated half values round upwards. |
| `projection` | FITS display projection: `'XY'`, `'XZ'` or `'ZY'`. The end choice is used throughout. It must have been imported for 2D display. |
| `product` | Map family for this endpoint. The end choice is used throughout. A top-level `product` takes precedence. |
| `volumes` | Settings for individual existing volumes, described below. |

Omitted values come from the initial loaded scene. Omitting a setting from the
end does **not** copy it from the start. Set both endpoints when you want to
specify an interpolation explicitly.

For numeric settings listed as animated below, FRELLED calculates intermediate
values. Fixed choices use the end settings throughout.

## display: FITS appearance

These numeric settings animate:

| Name | Meaning |
| --- | --- |
| `live_low`, `live_high` | Data values at the transparent and opaque ends of the opacity range. Reversing the limits reverses the transfer. |
| `colour_low`, `colour_high` | Data limits for the colour range, used with independent colours. |
| `opacity` | Overall FITS opacity, from 0 to 1. |
| `clip_alpha` | Opacity threshold below which samples are hidden, from 0 to 1. |
| `base_colour` | `[red, green, blue]`, each component from 0 to 1. |
| `brightness` | FITS brightness, from -1 to 1. |
| `contrast` | FITS contrast, from 0 to 4. |

These choices remain fixed at their end values:

| Name | Meaning |
| --- | --- |
| `scheme` | FITS colour-scheme identifier, from the list below. |
| `log_scale` | `True` for logarithmic opacity transfer, otherwise `False`. |
| `independent_colours` | `True` to give colours their own limits and log choice. |
| `colour_log` | `True` for logarithmic colour transfer when independent colours are enabled. |
| `affect_transparency` | Apply brightness and contrast to opacity as well as colour. |
| `velocity_enabled` | Enable spectral-channel colouring where supported by the display mode. |
| `velocity_scheme` | Colour scheme for spectral-channel colouring. |

`colours_initialized` is an internal initialisation flag present in snapshots.
Leave it inherited rather than using it as a display control.

Colour-scheme identifiers are:

```text
GREY, hot, cold, fire, red, yellow, green, cyan, purple, highcont,
jet, RdBu, cool, RdYlBu, RdYlGn, Spectral, viridis, plasma, hsv, brg,
gist_rainbow, rainbow, nipy_spectral, prism, Accent, PuOr, autumn
```

## export and global

| Group | Name | Meaning |
| --- | --- | --- |
| `export` | `low`, `high` | Requested encoding bounds for FITS image exports. `high` must exceed `low`. Both animate. Changing them may require new exports. |
| `global` | `spectral_stretch` | Spectral-axis display stretch, at least 0. Animated. |
| `global` | `height_scale` | Heightfield scale. Animated, but used only when heightfield display is already enabled in the setup. |
| `global` | `background` | Background `[red, green, blue]`, each from 0 to 1. Animated. |

The endpoint interface does not expose a switch for enabling heightfields or
their other setup options. Retain those from an existing viewer when needed.

## camera

These names work inside either the shared `CONFIG['camera']` dictionary or an
endpoint's `camera` dictionary:

| Name | Meaning |
| --- | --- |
| `altitude` | Altitude in degrees, from -90 to 90. |
| `azimuth` | Azimuth in degrees. Numeric interpolation can include a full 0-to-360 turn. |
| `target_x`, `target_y`, `target_z` | Camera target in Blender world coordinates. |
| `distance` | Camera-to-target distance, at least 0.0001 Blender world units. |
| `fov` | Orthographic field of view in Blender world units. Zero uses the region fit. |
| `perspective_fov` | Perspective field of view in degrees, from 1 to 175. |
| `projection` | Fixed `'ORTHO'` or `'PERSP'` projection. |
| `turn_frames` | Fixed number of frames per full turn. Zero disables automatic turns. Positive values use the frame-1 turntable phase. |

With `animate_camera=True` and `turn_frames=0`, all eight numeric settings
animate. With automatic turns enabled, the end orbit supplies altitude/target
and the turn phase. Distance and FOV can still interpolate. With
`animate_camera=False`, the end pose and FOV are fixed.

**Shared camera settings take precedence over endpoint camera settings.** The
example puts its camera pose in the shared dictionary, so both endpoints get
the same pose. To animate a particular camera setting, remove that key from
the shared dictionary and put its start/end values in the respective endpoints.

Saved camera `matrix` and `base_azimuth` values are internal pose metadata.
Use the controls above rather than editing those fields directly.

## image and output

All `image` settings are fixed:

| Name | Meaning |
| --- | --- |
| `width`, `height` | Image dimensions, integers from 4 to 32768 pixels. |
| `title_size` | Relative size of region-axis and colour-bar titles, at least 0.01. |
| `title_gap` | Relative gap between titles and numerical labels, at least 0. |
| `bottom_left` | Show numerical region-axis labels at the bottom and left only. |
| `clip_fits` | Show FITS data only within the camera region's 3D box during capture. |
| `hide_others` | Hide other regions and their components during capture. |
| `format` | Still-image setting: `'PNG'`, `'JPEG'` or `'EPS'`. This does not select the animation output format. |
| `fov`, `perspective_fov` | Initial FOV settings, also accepted here. Use `camera` for endpoint FOV animation. |

`output` accepts:

| Name | Meaning |
| --- | --- |
| `path` | Image-sequence prefix, such as `C:/Results/Movies/cube.png`. Frame numbers are added, for example `cube_0001.png`. |
| `format` | `'PNG'` or `'JPEG'`. `'MP4'` is accepted but produces PNGs for this animation path. |

The animation interface does not encode MP4 or use a frames-per-second setting.
`output` replaces the corresponding output choices inherited from the saved viewer.

## map

The numeric controls that animate depend on the selected map family:

| Map family | Animated names |
| --- | --- |
| `FLUX`, `PEAK`, `MOMENT1`, `MOMENT2` | `minimum`, `maximum`, `opacity`, `brightness`, `contrast` |
| `FLUX_CONTOURS`, `PEAK_CONTOURS` | `minimum`, `maximum`, `step`, `factor`, `thickness`, `colour` |
| `RENZOGRAM` | `level`, `thickness`, `colour` |
| `ISOSURFACES` | `minimum`, `maximum`, `step`, `factor`, `opacity`, `colour` |

`minimum`/`maximum` set image-map limits or the first/last contour/surface levels.
`level` is the renzogram level. `step` is the interval for linear level spacing.
`factor` is the ratio for multiplying levels. `thickness` is line thickness
(at least 0.001). `colour` is `[red, green, blue]`, each from 0 to 1. `opacity`
is from 0 to 1. Map `brightness` and `contrast` are at least 0.

The following choices are also accepted and remain fixed at their end values.
Only the ones relevant to the selected family have an effect:

| Name | Choices and meaning |
| --- | --- |
| `scaling` | `'ACTUAL'` for physical values or `'NORMALISED'` for fractions from 0 to 1. Applies to levels and limits. |
| `spacing` | `'ADD'` for linear level spacing or `'MULTIPLY'` for multiplying levels. |
| `stretch` | `'LINEAR'` or `'LOG'` for image-map transfer. |
| `image_palette` | Colour-scheme identifier for image maps. |
| `palette` | Colour-scheme identifier for contours/surfaces, or `'SINGLE'` for a single colour. |
| `colour_by` | For integrated/peak contours: `'SPECTRAL'` or `'LEVEL'`. |
| `colour_range` | Spectral colouring range: `'GLOBAL'`, `'LOCAL'` or `'SELECTED'`. |
| `display` | `'OPAQUE'` or `'TRANSPARENT'` for image maps and surfaces. |

The shared map settings record also contains numeric fields irrelevant to some
families. For example, `thickness` has no surface meaning. Only the animated
names in the family table interpolate. Other recorded numeric values remain at
their end values. Set `opacity` for surfaces, rather than `iso_opacity`, because
the animation interface translates that name.

## Individual volumes, sequences and overrides

An endpoint can address existing loaded volumes using `volumes`:

```python
'volumes': {
    'active': {'display': {'opacity': 0.2}},
    'stable-volume-id': {'display': {'opacity': 0.5}},
}
```

Use `'active'` or the stable volume ID, not the display name or list position.
The user settings within each volume entry are `display`, `export`, `visible`,
`projections`, `sparse_factor`, `source` and `name`.
`display` and `export` accept the controls listed above. `visible` is a Boolean.
`projections` is a list of imported projections, such as `['XY', 'XZ', 'ZY']`.
`sparse_factor` is a nonnegative integer (0 means all slices). `source` is the
input FITS path and `name` is the volume label. These last five settings are
fixed at their end values. Sampling must remain compatible across volumes.
Use `sequences` for changing FITS sources between frames. Entries configure
existing volumes and do not create additional loaded volumes.

Snapshots also contain source identities, exporter identifiers and manifests.
Those describe the prepared data and assets. They are not user controls and
should be retained from the setup.

Explicit source filenames can be supplied for every frame:

```python
'sequences': {
    'active': {
        '1': r'C:\Data\first.fits',
        '2': r'C:\Data\second.fits',
        '3': r'C:\Data\third.fits',
    }
}
```

A sequence can instead be one filename with a final numbered suffix, such as
`cube_001.fits`. FRELLED replaces the suffix with each animation frame number.
The same rule is enabled for the active volume by `animate_fits=True`. Existing
filename padding and supported compressed FITS suffixes are retained. All
required files must exist and have compatible grids/calibration/sampling.

`overrides` accepts exact numeric values keyed by frame number:

```python
'overrides': {
    '50': {'volumes': {'active': {'display': {'opacity': 0.25}}}},
    '51': {'volumes': {'active': {'display': {'opacity': 0.12}}}},
}
```

Override groups are `volumes` (containing `display` and/or `export`), `global`,
`camera`, `map` and the scalar `slice`. Only the animated numeric fields listed
above are allowed. Overrides take precedence over interpolated values.
Camera overrides require `animate_camera=True`, and automatic turns still
determine azimuth when `turn_frames` is positive. For custom camera poses,
use `turn_frames=0`.

## Interpolation and settings inherited from the scene

Most numeric controls interpolate linearly. New packages use equal ratios for
log-selected FITS limits, log-selected image-map limits and multiplying
contour/surface limits/factors. Zero endpoints or a sign change use linear
interpolation. Other controls, including overall opacity, remain linear.

This configuration interface covers the settings listed here. Region geometry,
axes styling, annotations, heightfield enabling/options, component mode,
analysis choices, header edits and other scene features come from the saved
viewer or empty template. Arbitrary GUI property names are not additional
top-level configuration settings.

This reference was checked against `configure_endpoints`, the snapshot field
lists, the numeric animation registry, the preparation worker and the relevant
property definitions. The particle additions are covered by the Stage 25
animation checks.
