# Stage 29 — loading visibility and texture controls

Implemented and accepted by Rhys on 9 November 2026. Stage 29 is complete.

## Requested changes

- Main data controls labels its bounds “Manual data range”. Help content remains
  Rhys's responsibility.
- Encoding controls places help beside its introduction, below Blender's panel
  placement handle. Text reserves room for the icon at normal/narrow widths.
- “Rebuild textures” and “Inspect textures” are available in Encoding controls.
  They are disabled during operations and stack vertically in a narrow panel.
- Main replacement loads hide FITS during the operation while preserving the old
  dataset until successful activation. Different-image 2D/3D switches also hide it.

## Implementation

`viewer/jobs.py` captures “Show FITS” in the active job and unchecks it before
starting a main load. It reapplies visibility to the job's scene explicitly.
Success restores the captured value after the transaction disposes of the old
geometry, then primes GPU views. Cancellation and failure remove staged data and
restore visibility of the retained dataset. An initially unchecked box remains
unchecked. `loading_shortcuts.apply_auto` keeps the temporary hidden state when
applying automatic defaults. Data-level queries and export-only jobs do not hide.
Selected-volume reload/add operations keep their preceding behavior.

`image_variants.request_mode` uses the guard only when associations require a
staged replacement. Shared-image mode switching keeps its existing path. Cached
preview-to-3D recovery also uses the guard because its image coverage changes.

`encoding_controls.py` provides production versions of the local precision-demo
tools. Rebuild uses current manual load settings and cached exports where valid.
It retains the existing single-volume/no-Multi-component restriction. Appearance
and spectral stretch are restored inside `volumes.commit`, within its rollback
boundary. New exports and half precision follow the regular encoding controls.

Inspection enumerates FITS images bound to the scene's generated materials,
including an already built inactive mode. It excludes other scenes' independent
precision copies. It reports actual GPU formats, estimated base GPU bytes and
the disk sizes of distinct existing files. The GPU estimate excludes mipmaps and
other allocations. Unbuilt saved variants are not counted. Packed-only images
can contribute GPU bytes while their absent external files contribute no disk
bytes. The panel marks the output “Last inspection” since it is a snapshot.

## Validation

Blender 5.2.1 checks used synthetic small FITS cubes and isolated TEMP working
directories, image repositories and GUI configuration. Supplied inputs, durable
image repositories and normal user preferences were not altered.

- [22 integration assertions](loading-visibility-evidence/checks.json), from
  `tools/check_stage29_loading_visibility.py`: first/replacement loading, retention
  of the old dataset while hidden, cancellation after staged geometry creation,
  activation rollback, worker failure, previous unchecked state, automatic loads,
  data-level/export-only jobs, shared/different mode image sets, switch cancellation,
  rebuild format/appearance/stretch, busy polls, scene isolation and registration.
- [92 existing encoding/loading assertions](loading-visibility-evidence/encoding-regression.json),
  from `tools/check_stage29_encoding.py`: file formats, automatic decisions,
  warnings, mode associations, packing/recovery and copied-scene precision.
- [Native checks and four GPU probes](loading-visibility-evidence/gui-checks.json),
  from `tools/review_stage29_loading_visibility.py`: PNG16 and float32 TIFF each
  reported R32F at full precision and R16F at half precision. The real rebuild
  operator retained appearance/stretch and restored visibility. Native staged
  replacement hid the retained geometry, then cancellation restored it.

Reviewed captures: [normal encoding](loading-visibility-evidence/encoding-normal.png),
[narrow encoding](loading-visibility-evidence/encoding-narrow.png),
[main label](loading-visibility-evidence/main-manual-data-range-normal.png) and
[hidden replacement](loading-visibility-evidence/replacement-hidden.png).

The first sandbox run could not start export workers (WinError 5). Approved
execution outside the sandbox completed the checks. Test development also
corrected two fixture assertions (an unowned default collection and the format
identifier). An initial native capture revealed clipped introductory text beside
the help icon. Adjusted wrapping and repeated native captures resolved that.

No full regression suite, new supplied-cube visual review or performance benchmark
was run. Rhys subsequently tested and accepted the loading and panel changes.
No claim is made about complete GPU memory accounting or every driver/format.

## Closing help review

Rhys completed [Main data controls help](../../../FRELLED%206/docs/help/display-main.md)
and [Encoding controls help](../../../FRELLED%206/docs/help/management-encoding.md).
Review checked the automatic/manual loading distinction, mode-specific previews,
separate image associations, precision controls, texture inspection and rebuilds.
The linear PNG16 numerical example was checked arithmetically. Warning wording
matches the automatic 5th–95th and median–95th percentile collapse checks and
states that finer losses and manual/live changes are outside their scope.
Final label, memory-use and reload wording corrections were verified.

Rhys chose to keep encoding details out of Main data controls help, omit its
temporary FITS hiding, and reserve finer format-specific discussion for a later
technical document. The final authored help was preserved. This closing review
changed no runtime code and did not repeat Blender tests. No push was authorised.
