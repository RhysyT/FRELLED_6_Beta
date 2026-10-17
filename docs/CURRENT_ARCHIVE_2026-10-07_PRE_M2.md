# Current handoff — 2026-10-07

## Current scope and next action

Stage 10 **M0 and M1 are complete and accepted by Rhys on 7 October 2026**. He confirmed that both masking and FITS cubelet creation work exactly as intended and accepted the Miriad roadmap. Stage 9 also remains complete and accepted. Rhys will begin a new conversation for **M2: standalone spectral extraction and baseline fitting**, without a spectral GUI. M2 has not started. Read the Miriad roadmap's M2 contract and the reference audit before implementation, and keep later milestones separate.

The [Miriad Roadmap](MIRIAD_ROADMAP.md) contains the accepted M0–M7 specification, status and gates. Stage 10a–10c's wider UI/UX/features remain separate. The main roadmap's stale stage-9 acceptance text has been corrected. The previous handoff is preserved in [the 7 October archive](CURRENT_ARCHIVE_2026-10-07.md), with its relative links unchanged.

## Native FITS operations

Authoritative code is `FRELLED 6/viewer/fits_operations.py` (no Blender imports) and `fits_export.py` (geometry adapter, two operators and overwrite review), registered through the existing viewer package. No master blend update is required. The [implementation report](../FRELLED%206/docs/FITS_OPERATIONS.md) records behaviour, checks and limits.

“Mask FITS” defaults to the Analysis directory and `<source>_masked.fits`. It masks actual selected-region interiors at voxel centres, with analytic transformed primitives and validated closed meshes for edited geometry. Open Monkey geometry and unapplied modifiers are rejected. Selected regions are combined as a union. Outside values and existing invalid pixels are preserved. Integer data is promoted exactly to floating point where possible. Unrepresentable int64 values are rejected.

“Make FITS” defaults to the Analysis directory and creates `<source>_<region-name-and-number>.fits` using each region's rectangular enclosing bounds, clipped to the cube. It preserves supported singleton axes and HDU placement, shifts primary/alternate WCS reference pixels, retains other HDUs and writes provenance HISTORY. Both operations preserve the Analysis/Display choices and selection. Source overwrite is blocked, existing outputs require confirmation and writes are staged. Per-file cubelet errors report completed and failed products.

Compressed selected images are exported as ordinary image HDUs to avoid requantization. Scaling metadata is handled using physical values. Exports currently run synchronously with a busy cursor and load the selected image into memory. Large cubes/complex meshes may pause the interface. No mid-export cancellation is implemented. New outputs require a filesystem supporting atomic hard links. Tabular WCS cropping is rejected. Wider distortion-header/filesystem coverage remains limited.

Validation: 54 standalone science checks, 19 background Blender checks and five real-data checks passed. Coverage includes exact masks, transformations, integer/scaled/unsigned/quantized data, WCS offsets, source protection, partial failures, selection/input preservation and save/reopen. Real M33/Virgo cubelet values and WCS were compared. M33 sphere masking preserved outside values. Both supplied FITS hashes remained unchanged. Native file browsers and overwrite confirmation were exercised with isolated preferences. Four screenshots were inspected, and cancellation wrote nothing. Confirmation is deferred into the main window after the file browser closes. These checks are not user acceptance or a large-volume benchmark.

## Miriad reference foundation and accepted future decisions

The [reference audit](../FRELLED%206/docs/MIRIAD_REFERENCE_AUDIT.md) and hashed manifest map two M33 and four Virgo examples to the original 80-channel M33 and supplied 520-channel Virgo cubes. The smaller M33 cube is not a reference for these logs. Numerical dependencies, including the NSWC solver helpers, were retrieved at a pinned CSIRO revision and retained as reference material with notices. No Miriad executable or spectral implementation was run.

The supplied Fortran and newer upstream source differ, including spectral-column precision and unit-case handling. The example spectra use the higher-precision output layout. Examples therefore govern AGES formatting, while supplied source plus recorded differences guide numerical reproduction. Historical binary/library versions remain unknown. Recoverable numerical helpers are now available, so no additional source is currently requested.

Accepted decisions: direct Analysis FITS input, exact shapes for masking, rectangular cubelets, standalone numerical parity before spectral GUI, Point weighting by default, baseline exclusion of the profile plus an independently controllable 50 km/s margin, and a default radial position-fit tolerance of three pixels. Failed fits stop that region rather than silently falling back. Quick runs analysis/preview but saves only inputs. Full adds AGES products and requires Rhys's real parser/upload check. Plotting will use a separate Matplotlib/PySide6 window after parity acceptance. Improved fitting remains a later selectable mode. No plotting backend was installed during M0/M1.

## Established baseline and limitations

Earlier display, multi-volume/component, heightfield, Analysis axes, navigation, region, stage-8 maps and stage-9 query work remain accepted. Sum flux remains a placeholder. Stage-9 details and service limitations are in the [advanced-catalogue report](../FRELLED%206/docs/ADVANCED_CATALOGUES.md), [HTML report](../FRELLED%206/docs/CATALOGUE_HTML.md) and [native help report](../FRELLED%206/docs/CATALOGUE_HELP.md). Do not reopen accepted work because historical reports still say review pending.

External Python in `FRELLED 6/viewer/` is authoritative. Data `(x,y,channel)` maps to Blender `(x,channel*stretch,y)`. Spatial image centres use half-pixel offsets, spectral planes use integer channel positions. Preserve selectable regions/outlines and user preferences. Execution rules are in [BLENDER_WORKFLOW.md](BLENDER_WORKFLOW.md).

Native close-save can bypass FRELLED routing and overwrite the master. Portable packaging, cache pruning, full-range scalar storage, opacity compensation, arbitrary 4D/ambiguous-HDU selection, wider headers and the default 2.7 keymap remain deferred. Cache quantization and large-volume memory/shader pauses remain known limits. Do not rerun settled benchmarks without a task-related reason.

Use [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md) as an on-demand link directory. Preserve supplied data, legacy sources, earlier prototype blends and `User Stuff/`. Keep the roadmap concise and distinguish implementation, actual checks and user acceptance.
