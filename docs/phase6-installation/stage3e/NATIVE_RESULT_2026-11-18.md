# Stage 3E — assessed Mint full-viewer and spectrum result

**18 November 2026: the supplied native report passes the bounded Stage 3E
integration scope. Windows and Mint now have passing full source-viewer startup
and real FITS-to-spectrum evidence.** The tested candidate remains experimental.
Accepted Qt 6.11.2 pins and release support policy are unchanged.

The attachment is the Stage **3E** full-viewer report. Its
[original bytes](evidence/LINUX_STAGE3E_VIEWER_REPORT.txt) and five PNGs were retained.
The [assessment receipt](evidence/linux-assessment.json) records SHA-256 values
for the report, submitted image ZIP and extracted images. Its manifest identity
matches the corrected r2 bundle exactly. [The assessor](../../../tools/assess_stage3e_result.py)
parses the returned JSON as evidence and does not execute attachment contents.
No completed probe was rerun.

## Native result

The job is `stage3e-viewer-_xywm05c` in Rhys's retained r2 folder. The
[structured result](evidence/linux-result.json) identifies Blender 5.2.1 LTS,
bundled Python 3.13.13, stock NumPy 2.3.4 and OpenImageIO 3.1.13.1.
The driver and viewer exit zero. All **23 expected assertions** pass:

- Exact trusted template startup and full viewer registration.
- Eighty XY maps loaded from the copied M33 cube, with image files inside the
  private job's project assets.
- Two actual spectral operator runs delivering all 80 extracted channels to the
  unchanged native spectrum window. Their 3-by-3 averages differ from the
  independent FITS mean by at most **9.94e-8** native intensity units, the same
  negligible float32 rounding seen on Windows.
- Native **xcb**, matched Qt 6.9.3 and the cursor library loaded from this job's
  private `lib/libxcb-cursor.so.0`. Qt comes from the fresh private-dependencies
  site and remains outside Blender.
- Normal window closure returns zero. Blender's close-plot action stops its
  owned tree and retains completed science. Cancellation at the test barrier
  before extraction records cancelled status and leaves no pending products.
- All three recorded workers stop and the outer tree is empty. Normal
  preferences, 36 selected stock metadata files and the verified bundles/input
  retain their recorded identities.

The log's FITS warnings describe Astropy normalising M33's old date/spectral
header conventions. They are not failed assertions or evidence of a new
extraction defect. The original FITS file remains protected. The report does not
provide a separate machine-wide final process enumeration beyond its owned-tree
checks, and no broader process claim is made here.

## Image assessment

The [spectrum window](evidence/linux-normal-close-window.png) and
[exported plot](evidence/linux-normal-close-spectrum.png) were independently
inspected. The spectrum, labels, controls, profile boundaries, peak and width
markers are readable without obvious clipping. The second window and export
are byte-identical to their respective first captures, so the same visual
assessment applies to both submitted pairs.

The [Blender screenshot](evidence/linux-viewer-startup.png) shows the FRELLED
panels and selected `M33_001` region, without a blocked-script popup. It also
explicitly shows **“Compiling EEVEE engine shaders”**. It does not capture the
finished rendered cube or establish satisfactory GPU/volume display behaviour.
Rhys separately reports that M33 became visible, though with poor display settings.

As clarified with Rhys, the probe deliberately called **Quick preview in 3D**.
For M33 this selects the shortest projection, XY, with 80 maps. It retained the
template's manual 0–100 data/display range and low opacity rather than choosing
automatic data levels. Limited visibility under those settings is expected.
No display defaults or rendering/scientific code were changed in response.

## Boundary and continuation

Stage 3E is complete for this bounded **source-viewer** experiment. It does not
establish installed extension lifecycle, first-run folders, production dependency
discovery, native OS file dialogs, animation rendering, broad GPU coverage or Mac
support. Cancellation mid-extraction was not tested by its pre-extraction barrier.
The older Qt release/native-library maintenance and distribution decisions remain
open. Keep the prior C/Qt/Cursor/r2 bundles and jobs intact.

Rhys authorised continuation of Phase 6. The next bounded work is
[Stage 3F source and saved-project launcher portability](../stage3f/README.md).
It addresses the Windows-only generated reopen launcher without repeating M33
conversion or spectrum extraction. The installed dedicated launcher/profile and
first-run working-folder integration remain later steps.
