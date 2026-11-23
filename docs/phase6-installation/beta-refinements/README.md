# Pre-beta refinements — 23 November 2026

Rhys confirms all these refinements pass on Windows. **No extension or setup ZIP was built.** Existing
beta.3 packages retain their previous source. Gallifrey uses X11, confirmed by
Rhys, but its new help sizing still needs a native check.

## Changes

- `viewer/ui.py`: sparse factor is an ordinary integer field. Getter/setter
  callbacks clamp it between zero and the longest axis of the selected display
  FITS file, including before loading. Header metadata is cached by file identity.
  An offline packed project can use its manifest dimensions. Selecting a
  different Analysis file does not change this bound.
- `viewer/help_window_geometry.py`, `help_window_x11.py`, `panel_help.py`:
  Linux/X11 now identifies this Blender process's windows and resizes only the
  newly opened help window. Its initial size is one third of the calling
  Blender window's width and half its height, limited by the desktop work area.
  Existing Windows monitor-relative sizing is retained. The X11 implementation
  uses [public Xlib APIs](https://www.x.org/releases/X11R7.6/doc/libX11/specs/libX11/libX11.html),
  with a scoped error handler for windows that disappear during enumeration.
  Native Wayland resizing is outside this change.
- `viewer/launch_keymap.py`: the installed Blender 5.2.1 default was observed
  as 15 degrees. Launchers now set the session rotation increment to 5 degrees
  after disabling preference autosaving. No normal preferences were saved.
- `viewer/figures.py`: explicit Screen/Print selection also sets all existing
  region axes and the default for new region axes to white/black. Each axes
  snapshot retains its own label size and line width. Manual regional colour
  choices remain possible afterwards. Main axes colour pickers remain independent.
- `viewer/figure_blackground.py`, `figure_export.py`, `camera_animation.py`:
  Print's "Enable blackground" checkbox sits below "Show camera". It defaults
  on for each figure camera. Screen always suppresses the backing, while a
  user's unchecked Print choice survives switching presets and saving/reopening.
  Before a camera exists, the checkbox supplies the default for its creation.

The backing is an unselectable mesh with a black emission material, generated
behind the furthest region corner. Its outline matches the region bounding box
as projected through the camera, so the normal orthographic sky-facing view has
the exact rectangular region dimensions. It also handles rotated orthographic
and ordinary perspective views. A perspective box crossing the camera eye plane
has no finite backing and is suppressed. Region/camera changes update the mesh.
It appears in camera preview and image capture, and hides outside camera view.
Clearing the camera removes its backing, mesh and unused material. It has no
map visibility controls. Simultaneous independent camera views in one scene
remain outside the validated scope.

The new help entry is a placeholder for Rhys. The existing preset sentence was
corrected from grid colours to main/region axes colours. No other help prose or
manual drafts were revised.

## Validation

**79 passing checks**, using Blender 5.2.1 on Windows:

| Check | Passed | Evidence |
| --- | ---: | --- |
| New integration/render/lifecycle checks | 23 | [checks.json](checks.json) |
| Native sidebar, viewport export and Windows help sizing | 5 | [gui-checks.json](gui-checks.json) |
| Existing figure-camera regression | 18 | [stage14-checks.json](stage14-checks.json) |
| Existing display-preset/font/world regression | 33 | [stage11-checks.json](stage11-checks.json) |

The existing preset regression now expects the requested black/white regional
colours and still checks subsequent independent regional colours. New render
checks use a translucent red test plane to verify black behind visible data,
white outside the region, and restored white when unchecked. Both offline Eevee
and the actual viewport capture were checked. Real M33 headers/axes and the
existing real-M33 map/camera regression were also exercised.

Screenshots were inspected: [Figure setup](figure-panel.png),
[numerical sparse entry](sparse-panel.png), [Windows help](help-window.png),
and [viewport output](viewport.png). The sparse screenshot is zoomed into axes
in the viewport because it is checking the sidebar after leaving camera view.

Test files are in `../Beta Release Testing/B5/n23/`, outside Git, with isolated
existing config/scripts/datafiles/extensions directories and preference
autosaving disabled. The longest planned output path was 146 characters.
Retained output was approximately 2.25 MiB. No full regression, installation
sweep, dependencies, package build, push or user-data cleanup was performed.

For the outstanding Gallifrey check, the source route uses the known executable:

```bash
FRELLED_BLENDER=/home/rhys/Programs/blender-5.2.1-linux-x64/blender ./Open_FRELLED.sh
```

Opening, closing and reopening two different help pages should produce separate
compact windows, leave Blender's main window unchanged and retain normal manual
resizing. This native behaviour has **not** been established by the Windows checks.

## Next package

Rhys requests the supplied `M33.fits` as a bundled starting example, matching
earlier FRELLED versions. The [package contract](../stage4a/PACKAGE_CONTRACT.md#explicit-exclusions)
records that explicit exception to the FITS-input exclusion. Select and verify
only this sample during the next authorised build, after these modifications
are approved. The sample has not been copied into Git or a new extension here.
