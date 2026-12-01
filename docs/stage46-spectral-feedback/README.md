# Stage 46 — First spectral user feedback, 30 November 2026

The production source now has a separate FITS chooser in "Spectral analysis".
Selecting or typing an Analysis "Files" path copies it to the spectral field.
A spectral selection affects only spectra. Older viewers initialise the new field
from Analysis, while an explicit saved spectral choice survives reopening.
Project README source records include the independent external FITS file.

## Coordinates and velocity ranges

Previously, region geometry was interpreted as pixel coordinates in the Analysis
cube. Replacing a truncated cube with a full-length cube could therefore move the
inferred spectral centre and automatic X range. The new implementation transfers
the displayed region's sky and spectral coordinates into the spectral cube before
building the immutable worker request. A loaded display supplies its actual
manifest source, even when Analysis has subsequently selected a different file.
Without a loaded display, the Analysis file supplies the region reference.

[spectrum_coordinates.py](../../FRELLED%206/viewer/spectrum_coordinates.py) uses
the existing header-overlay-aware coordinate engine with a common frequency WCS,
then Astropy's [pixel_to_pixel](https://docs.astropy.org/en/stable/api/astropy.wcs.utils.pixel_to_pixel.html).
Both transfer directions must agree within 0.0001 pixels. Distinct files require
usable celestial and spectral WCS. A same-file request retains the existing
pixel-only behaviour. No observer reference-frame correction is introduced.

Transferred geometry supplies the extraction centre, automatic width, profile
bounds and other regions' baseline masks. The centre itself is transformed
separately from the mesh bounds so a nonlinear conversion does not substitute a
bounding-box midpoint. Explicit widths remain pixels of the chosen spectral cube.
Manual ranges and masks remain in the selected plot-axis units. Channel/pixel
output refers to the spectral cube. Differing dimensions alone produce no warning
in the spectral panel. Analysis's existing dimension warning remains appropriate
to that panel and is unchanged.

"Cursor to fit" and "Move to fit" transfer spectral-cube fitted positions back to
the original region coordinate reference. Saved results retain that reference's
file identity and accepted header overlay. Changed inputs/reference headers require
a new run before applying fitted positions.

The supplied representative 1,000–1,500 versus 16,000–20,000 km/s observation was
not available as an exact numerical fixture. These checks reproduce the
channel-origin failure class. Rhys's 1 December review confirms all four original
changes, including correct world-coordinate measurements with a separate cube.

## Plot lifecycle and wording

The existing process ownership remains in place. Once the worker publishes final
region results, `spectrum_ui.busy()` becomes false even while its Qt preview
remains alive. Other FRELLED panels can then be used. The spectral job controls
still permit one job/preview at a time. Closing the preview or cancelling it
retains the existing cleanup behaviour. Project moves, saves and spectral output
renames retain their existing guards while a preview is open.

The "Range" tooltip now ends with the requested sentence:
"Press again to manually specify the exact range."
The new help section is a placeholder for Rhys to complete.

## Checks actually run

The final isolated Windows run in `../Beta Release Testing/S46/r4` passed
**37 assertions**, retained in [feedback-checks.json](feedback-checks.json).
It used a small synthetic 201-channel cube and a 51-channel crop, never an
8k image cube. The cropped source at channel 25 maps to full-cube channel 125,
velocity 1,250 km/s. Its automatic X limits are -750 to 3,250 km/s and its
automatic profile limits are 1,150 to 1,350 km/s.

Checks cover one-way file synchronisation, chooser execution, external-source
recording, reversed spectral direction, changed spatial sampling, radio/frequency
conversion, a singleton Stokes axis, missing-WCS rejection, automatic masks,
automatic/explicit widths, symmetric/manual limits, fitted cursor/region positions,
a full Analysis file with a cropped display manifest, actual worker extraction, a visible
native Qt plot, released Blender panel busy state, cancellation and project
save/reopen through `viewer.saving.save_project`.

The final [Blender panel](blender-preview.png) and
[Qt spectrum window](spectrum-window.png) were visually inspected. The former
shows the spectral chooser, completed plot status and available Navigation
controls. The latter shows the expected source and X range.

The existing focused suites passed in `../Beta Release Testing/S46/rg`:

| Suite | Assertions | Evidence |
| --- | ---: | --- |
| Spectral controls | 84 | [JSON](spectrum_controls.json) |
| Spectral refinements | 69 | [JSON](spectrum_refinements.json) |
| Blender lifecycle integration | 61 | [JSON](spectrum_integration.json) |

That is **251 passing assertions** including the new native check. Existing
controls also extract the supplied M33 and NGC 2903 cubes. A final error-message
wording change does not alter those scientific paths.

The general regression launcher stopped before execution because its script
inventory already omits numerous post-21-November scripts, as well as the new
checks. The three selected scripts were instead run through the maintained
`regression_execute.py` wrapper with isolated resources. The unrelated inventory
was not changed. `run_spectrum_feedback_regressions.py` records this bounded route.

Initial native attempts exposed test-observer import and controller-argument
errors, recorded in S46/r1 and r2. Corrected r3 passed 34 assertions. R4 adds mask
and spatial-sampling checks and captures the expanded panel. No production
failure was hidden by those observer corrections.

The checked longest expected final-native product path was 168 characters.
Preferences, extension resources, temporary files and image-repository settings
were isolated. No task-owned Blender or Qt process remains. User help/manual,
Roadmap and instruction edits outside this scope remain untouched.

## Final spectral refinements — 1 December 2026

The "Manual" button now has the exact tooltip "Open the MIRIAD/mbspect reference
manual in a web browser." A dedicated operator delegates to Blender's URL opener
with the existing MIRIAD manual address. A mocked browser checks the actual native
operator and URL without opening a browser during the test.

Automatic baseline masks ignore objects whose region type is `WHOLE_CUBE`,
including renamed or selected Whole Cube regions. Unselected Whole Cube regions
are omitted before snapshot geometry processing. Selected ones retain their type
in the request snapshot so they can be analysed but cannot mask other targets.
Ordinary regions, manual masks and target-profile exclusion keep their behaviour.

The final native run in `../Beta Release Testing/S46/r5` passes **44 assertions**:
[native evidence](followup-feedback-checks.json). Its
[panel screenshot](followup-blender-preview.png) was visually inspected.
The controls suite in S46/rg2 passes **88 assertions**, including a numerical
comparison showing that adding a Whole Cube leaves the ordinary target's fitted
baseline unchanged. It also confirms that an ordinary cuboid covering the same
extent still contributes a mask: [controls evidence](followup-spectrum-controls.json).
The 69 refinement and 61 lifecycle assertions pass again, for **262 passing
assertions** overall. [Execution records](followup-results.json) retain the rerun
report paths. These are focused checks, not a full regression run.
No task-owned Blender or Qt process remains.

## Development and delivery

`Open_FRELLED.cmd` remains the source-development route. A restart reads this
checkout's external Python without building or reinstalling an extension. The
native ZIP remains the user distribution route. This task did not rebuild or
publish a package, push Git, or start Linux packaging. The accepted Windows
6.0.0-beta.20261130.2 ZIP therefore predates these source changes.

For another isolated native check, `FRELLED_WORK_DIR` can be set to a short fresh
folder under `Beta Release Testing`, then the bundled Blender Python can run
`tools/run_spectrum_feedback.py`. An optional argument names a fresh run folder.
The retained test scripts are specific to the maintained source checkout.
