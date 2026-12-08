# Stage 40 — intensity changes during Edit Mode, 8 December 2026

Ready for Rhys's review. Stage 40 remains open. This follows the provisional
[selection/editing implementation](STAGE40_SELECTION_AND_MAPS.md).

## Reproduction and cause

Rhys supplied three M33 screenshots: default "Load data", Maximum selected while
editing the selectable FITS mesh, and Maximum selected directly in Object Mode.
The editing sequence retained the bright accumulation-like appearance. He also
reported weaker-than-expected subsequent intensity changes and an intermittent
Eevee prompt when disabling "Show FITS".

The native appearance graph was the cause of the reproducible fault.
`native_fits.py` hides native Eevee FITS drawing through a transparent shader
switch, preserving Blender's mesh picking and editing overlays. An appearance
update calls `lookup_transfer.route`, which previously reconnected the lookup
shader directly to the group output, bypassing the visibility switch. Its factor
remained set to hidden, so the renderer's check accepted a disconnected switch.
Native standard accumulation then drew underneath the GPU result. This also
explains why changing GPU methods could produce only a weak visible difference.

The old routing code at `1f83e9f` reproduces the bright result with an actual
default automatic M33 load. The [before screenshot](edit-transitions/maximum-before.png)
and [baseline record](edit-transitions/BASELINE.json) retain the reproduction.
The earlier tests selected each method before entering Edit Mode and checked
nonempty output. They did not compare the displayed result against the normal
Object Mode route.

## Changes

`native_fits.appearance_input` returns the native appearance socket upstream of
the visibility switch. `lookup_transfer.build` and `route` now use that socket,
so appearance changes keep the switch connected to the group output. Hidden-state
checks also verify the output connection. Suppression repairs an existing bypass
while retaining whichever native appearance was selected most recently.

Eevee restoration still disables the switch and retains native appearance.
Selectable mesh drawing, vertices, selection outlines, the existing BMesh reader
and the original quad-slice geometry requirement remain. No UI wording, default
display values, fallback eligibility or confirmation policy changed.

## Validation

The new [focused check](../../tools/check_stage40_edit_transitions.py) passes
[41 checks](edit-transitions/RESULTS.json), with its [log](edit-transitions/CHECKS.log).
For all six intensity methods, native viewport screenshot pixels match exactly
between the locked Object Mode reference, a method selected inside Edit Mode and
the result after returning to Object Mode. Main axes and selection overlays are
hidden only for these pixel comparisons, to exclude native antialiasing and edit
highlights. The reference captures use locked meshes, whose Bounds route avoids
the native shader fault independently of the repair.

Consecutive method changes without leaving Edit Mode, velocity enabled while
editing, detection and repair of a deliberately bypassed switch, native Eevee
restoration and "Show FITS" off/on in both modes also pass. The
[corrected Maximum screenshot](edit-transitions/maximum-after.png) was inspected
alongside the baseline. Its appearance matches Rhys's third screenshot.

| Related regression | Checks | Record |
| --- | ---: | --- |
| Picking, live editing, maps, mode changes and save/reopen | 93 | [Selection](edit-transitions/SELECTION.json) |
| Velocity colours and reversible intensity choices | 75 | [Velocity](edit-transitions/VELOCITY.json) |
| GPU failure confirmation and cancellation | 19 | [Confirmation](edit-transitions/CONFIRMATION.json) |
| Renderer returns and multi-volume visibility | 43 | [Modes](edit-transitions/MODES.json) |
| Figures, animations and native capture restoration | 60 | [Export](edit-transitions/EXPORT.json) |

Together with the new suite, **331 checks pass**. The selection regression retains
native overlays and its Edit Mode screenshot was inspected. Numerical comparison
does not establish every possible interactive editing sequence. Arbitrary
topology edits, other GPU backends, native Linux and large-cube performance were
not newly tested.

The unexpected "Show FITS" prompt was not reproduced, including off/on while
editing. No speculative fallback-policy change was made. Rhys's manual review
of his sequence and any further reproducible prompt remains the next action.

## Repeating and retained fixtures

`tools/run_offscreen_export.ps1 -Check edit_transitions` runs the focused suite.
Adding `-RoutingRef 1f83e9f` loads only the preceding two routing modules from
local Git into the test process, without editing the checkout. The baseline
fails the visual comparisons and graph checks as expected. Its older repair
assertion used the faulty hidden-state predicate and is not evidence of repair.
The final suite additionally checks the actual output connection.

The final focused run is `../Beta Release Testing/P65/r6/`. The retained baseline
is `P65/r5/`. Related runs are `P64/r15` through `r18` and `P62/r14`. Each has
explicit isolated Blender resources, preferences, management settings and an image
repository. Default loads in the final checks declare a disposable project before
exporting. Generated paths remain below the Windows path limit.

One preliminary default-load diagnostic (`P65/r2`) inherited the retained P55 test
project and published an additional immutable bundle,
`M33__export__ba52a63c19a3485fa3f12c86f6fbbc53`, in its `Assets/Cubes`. It did not
replace the preceding bundle or save over the P55 blend. The new bundle was left
in place, without a cleanup or relocation. Subsequent runs correct the project
destination before loading. The P55 blend hash is checked by the final focused
and related save/export checks.

FITS inputs, the maintained viewer template and normal user preferences are
preserved. New saved projects use `viewer.saving.save_project`. No package,
installed extension, remote repository or release ZIP was updated.
