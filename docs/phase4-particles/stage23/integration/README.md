# Stage 23 — particles inside the M33 FITS display

26 October 2026. This is the Stage 23 validation requested by Rhys. The parent
directory's report records the final Stage 22 size default under its historical,
mistaken Stage 23 label. Production renderer code has not changed here.

**Stage 23 is complete and accepted by Rhys.** The files load and align with the
FITS grid, but **neither GPU nor native particles are occluded by FITS volumes**.
Rhys independently tested M33 with an effectively opaque galaxy display and found
no change in particle appearance between the generated channels. He attributes
the native appearance difference to its rectangular shape, not depth obscuration.
The screenshot contrast measurements below must not be interpreted as occlusion.

Reinvestigation is low priority because the combined display is expected to be a
niche case. Rhys reports recording the limitation in the roadmap's required help
files and final considerations. Rendering code remains unchanged. Stage 24 awaits
his next conversation.

## Files for practical review

The working delivery is `User Stuff/Testing/Stage23 FITS particles/`, beside this
checkout in the parent workspace:

- `Grids/` contains the eight text tables, instructions and `grids.json`.
- `Project/Open_M33 grids.cmd` opens the prepared M33 project through the maintained
  trusted launcher. It starts with the sparse channel-10 component in GPU mode.
- `Project/Assets/` owns the exported images. Original FITS and installation paths
  remain external. The particle tables are external sources in the sibling `Grids/`.

[The grid archive](m33-channel-grids.zip) retains all eight tables in Git as well.
Extract it anywhere convenient to use with an existing project.

M33 is 300 × 270 × 80 pixels. These files use **zero-based FITS x, y, z**, with
z equal to 10, 25, 50 or 65 directly. Each file contains exactly one static frame.
The `_001` suffix fixes the frame to 1 independently of the channel in its name.

| Plane z | Every pixel | Every third pixel in both x and y |
| --- | --- | --- |
| 10 | `channel10_step1_001.txt` | `channel10_step3_001.txt` |
| 25 | `channel25_step1_001.txt` | `channel25_step3_001.txt` |
| 50 | `channel50_step1_001.txt` | `channel50_step3_001.txt` |
| 65 | `channel65_step1_001.txt` | `channel65_step3_001.txt` |

Dense files contain 81,000 particles. Sparse files contain 9,000, with x and y
equal to 0, 3, 6, … . The three columns are positions only. There are no radii,
colours or displacement columns. Use "Single", "N-body" and "Custom" size.
Start with size 0.45, red colour and base opacity 1, then switch "GPU"/"Native".
Choose another file with the source-file control to compare channels or density.

## Settings and observations

The actual "Auto import" workflow loaded all three projections, with no sparse
slice sampling. Logarithmic opacity was then enabled. The final 38 captures each
assert and record that setting. Maximum FITS opacity is 0.1, the colour scheme
is Grey, and spectral stretch is 3.75. Auto-selected live bounds are approximately
0.0000193357 to 0.00418839. Particles use radius 0.45 pixels and opacity 1.

There are 32 face-on comparisons: four channels × two densities × two renderers
× both spectral directions. Four additional oblique views show the sparse planes
at channels 10 and 65. Two controls hide FITS for the sparse channel-25 plane.

- Both methods draw the expected plane, including the actual channel displacement
  when the cube is viewed obliquely. The background coordinate audit checks the
  positions inside both renderers, not just the input tables.
- GPU grids retain nearly all their red contrast with FITS visible. Moving the
  plane through the galaxy does not produce the expected foreground obscuration.
- Native grids look more washed out over M33. This attenuation is nearly invariant
  across the four channels and both spectral directions, so it should not be
  interpreted as evidence of correct ordering through the cube.
- Sparse planes make the galaxy easier to inspect. Dense planes make the difference
  between native blending and the GPU overlay especially clear.

As a diagnostic, sum `max(0, R - max(G, B))` over each viewport and divide by the
same renderer's no-FITS control. The sparse face-on results are:

| Method | Range over four channels and both spectral directions |
| --- | --- |
| Native | 0.46156–0.46203 |
| GPU | 0.99986–1.00014 |

These are screenshot colour-contrast ratios, **not physical transmittances**.
Small differences include antialiasing. Oblique views have different projected
footprints and some viewport edge clipping, so they are excluded from this ratio
comparison. This is a bounded single-GPU visual test, not a general transparency
correctness proof or performance benchmark. SPH, vectors, playback, figure export
and other graphics hardware were not tested in this stage.

## Evidence and reproduction

- [Low-channel side, sparse](comparison-low-step3.jpg) and [dense](comparison-low-step1.jpg).
- [High-channel side, sparse](comparison-high-step3.jpg) and [dense](comparison-high-step1.jpg).
- [Oblique plane placement](comparison-oblique-step3.jpg) and [FITS-visible/hidden controls](comparison-controls.jpg).
- [38 GUI cases](gui-checks.json), [16 actual-renderer coordinate checks](coordinate-checks.json),
  [pixel measurements](pixel-measurements.json) and [delivered-project reopen](reopen-check.json).
- [Preparation attempts and exclusions](attempts.md).

The generator checks exact text round trips, uniqueness and FITS bounds for all
eight tables. The trusted background reopen passed with the 9,000-particle source,
frame range 1–1, logarithmic display, visible FITS and all 650 exported images
present in the delivered project. It verifies embedded startup and external
source availability. GUI screenshots were taken before delivery from the same
saved scene in the isolated temporary project.

`tools/make_stage23_particle_grids.py` recreates the tables using `work_paths`.
`tools/review_stage23_fits_particles.py --prepare` runs inside background Blender
against a fresh template, followed by a GUI run against its saved project.
Create `<work root>/config` first and set `FRELLED_WORK_DIR` and
`BLENDER_USER_CONFIG` accordingly. The review script asserts the isolated config
and disables preference autosaving. Use trusted startup for the generated project.
`--check-data`, `--deliver` and `--reopen` provide the coordinate audit, default
Testing-folder delivery and background reopen checks. `--deliver` deliberately
uses the default Testing root. `tools/analyse_stage23_captures.py` creates the
sheets and diagnostic measurements with the scientific Python interpreter.

The regression inventory audit passes with 380 current tools and the unchanged
120-entry automatic selection. These three Stage 23 utilities have explicit manual
validation dispositions. The full regression suite was not rerun.
