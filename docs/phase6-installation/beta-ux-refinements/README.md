# General UX refinements — 24 November 2026

Production-source changes for Rhys's next beta refinement batch. No extensions
or installers were rebuilt and nothing was pushed. Native Linux testing remains
for the next agreed build.

On 25 November Rhys confirmed the Navigation text/tooltip, improved Clip Alpha
control and cursor placement. This supersedes the practical Clip Alpha uncertainty
below. Later [channel-lock refinements](../beta-channel-lock/README.md) relax
cursor slice locking when FITS is hidden.

## `viewer/ui.py`, `runtime.py` and `__init__.py`

The Clip Alpha mouse control uses a per-scene soft maximum equal to the current
Opacity. Its step is one hundredth of Opacity (for example, `0.001` at Opacity
`0.1`). At zero Opacity the soft range collapses to zero and the stored step
remains finite. The underlying hard range remains 0–1, so existing values and
deliberately typed values above Opacity are retained.

The displayed field uses the canonical `clip_alpha` ID-property value with
dynamic UI metadata, following the existing transfer-range control pattern.
The runtime detects bracket-path UI edits and invokes the appearance/isosurface
updates that ordinary RNA edits already request. Opacity edits refresh the range.
The UI cache is cleared on file loading and unregistration. No independent
normalised value or second clipping threshold was introduced.

[Twenty API checks](alpha-api.json) pass, including zero/small/full opacity,
hard/soft ranges, step size, retained typed values, scene independence and
isosurface notification after a bracket-path edit. The same 20 checks pass in
the [GUI session](alpha-gui.json), and its [layout screenshot](controls.png) was
inspected. The existing [61 isosurface checks](isosurfaces.json) also pass,
including clipping, legends, persistence and cleanup.

**The automated mouse-drag check was inconclusive.** Scripted drags did not perform the
intended adjustment. An early numeric-field attempt instead produced a single
`0.0037` increment at Opacity `0.37`. With the final slider, input automation
entered text-edit mode rather than completing a drag. Direct native-input
numeric entry was visibly confirmed as `0.200` at Opacity `0.370` and updated
the canonical value ([observation](alpha-entry.json)). The
[attempted drag check](alpha-drag-attempt.json) records its failed maximum-value
assertion honestly. It is not counted as passing evidence of the drag limit or
mouse feel. The helper's native-input mode excludes `--enable-event-simulate`,
which prevents ordinary OS mouse events in these test windows.

## `viewer/navigation.py`

Successful cube loading clears the routine "Cursor centred on the loaded cube."
status. The panel also suppresses that old success text in saved layouts.
Errors and other navigation results retain their status messages.
The "Centre cursor" tooltip now ends with:

> Press ALT+Home to centre the 3D view on the cursor.

Cursor placement solves the two screen-projection equations plus the current
view-space depth using NumPy float64 calculations. A cursor behind a perspective
view uses the view centre's depth, matching the native fallback. In 2D mode the
third constraint is the displayed slice plane, so placing the cursor does not
move it off that slice.

This avoids the precision loss in native perspective unprojection at FRELLED's
small `0.001` near-clipping distance and cube-sized world coordinates. The native
implementation derives its ray by subtracting nearby world-space points after
inverse projection ([Blender source](https://github.com/blender/blender/blob/main/source/blender/editors/space_view3d/view3d_project.cc)).
The local Blender measurements establish the observed problem independently of
that current upstream source.

## `viewer/interactions.py` and `runtime.py`

A scoped cursor operator shadows the active keymap's native cursor bindings in
FRELLED Object mode. It retains the native orientation operation, explicitly
uses `use_depth=False`, then replaces the position with the calculated point.
Normal Blender scenes retain their native cursor operation. Add-on bindings are
removed on unregistration and refreshed if the active keymap preset changes.
No saved user keymap is modified. The existing disabled Surface Project session
preference and its restoration on unregistration are retained.

The [baseline measurement](cursor-before.json) reproduced perspective misses of
about **27, 56 and 193 pixels** at view scales 100, 500 and 1500 with near clipping
`0.001`. Orthographic placement was accurate. Raising the near plane reduced
the error, supporting the precision explanation, but production clipping
distances were not changed.

The [corrected GUI measurement](cursor-after.json) passes **24 actual click
placements** within a **0.1-pixel tolerance**, including a second click from the
first cursor location. Coverage is perspective/orthographic views, three scales,
two near-plane distances, and one oblique view orientation. Another **18 checks**
verify XY/XZ/ZY slice-plane constraints in perspective. Five checks cover surface
projection remaining disabled, the aggregate click tolerance, ordinary-scene
scope and cleanup. These are synthetic view configurations, not loaded M33/VC1
cube sessions or native Linux runs.

The existing [32 navigation checks](navigation.json) pass, including coordinate
readout, sparse slice handling, session surface-projection settings and saving.
This script does not reopen its saved project.

## Check tools and remaining scope

`tools/check_beta_ux_cursor_gui.py` and `check_beta_ux_controls.py` retain the
focused checks. The existing isolated runner uses the established development
Blender and `work_paths` beneath `../Beta Release Testing/OS1/` (about **5 MiB**
total, including the preceding OS batch and exploratory attempts).
All eight affected/check Python files passed syntax parsing and the scoped diff
passed whitespace checks. No normal preferences were saved or dependencies
installed. Task-owned Blender windows were closed.

Rhys's 25 November feedback accepts the practical behaviour. Native Linux
confirmation remains pending for the next extension. The known Linux executable
is `/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
